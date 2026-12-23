# Adds the privacy manifest and the alert sounds to the App target, makes the app iPhone-only and sets the version.
# Called by configure-ios.sh (needs the xcodeproj gem, present on GitHub's macOS runners with CocoaPods).
require 'xcodeproj'
proj_path = File.expand_path('../ios/App/App.xcodeproj', __dir__)
project = Xcodeproj::Project.open(proj_path)
target = project.targets.find { |t| t.name == 'App' } or abort 'no App target'
group = project.main_group.find_subpath('App', false) or abort 'no App group'
files = ['PrivacyInfo.xcprivacy'] + Dir[File.expand_path('../ios/App/App/*.wav', __dir__)].map { |f| File.basename(f) }
files.each do |name|
  next if group.files.any? { |f| f.path == name }
  ref = group.new_reference(name)
  target.resources_build_phase.add_file_reference(ref, true)
end
# the app's own Swift code (copied by configure-ios.sh): compiled into the App target
swift = Dir[File.expand_path('../ios/App/App/Zij*.swift', __dir__)].map { |f| File.basename(f) }
swift.each do |name|
  next if group.files.any? { |f| f.path == name }
  ref = group.new_reference(name)
  target.source_build_phase.add_file_reference(ref, true)
end
files += swift
version = ENV['ZIJ_MARKETING_VERSION'] || '1.0.0'
build = ENV['ZIJ_BUILD_NUMBER'] || '1'
target.build_configurations.each do |c|
  c.build_settings['TARGETED_DEVICE_FAMILY'] = '1'           # iPhone only: no iPad screenshots needed for review
  c.build_settings['MARKETING_VERSION'] = version
  c.build_settings['CURRENT_PROJECT_VERSION'] = build
  c.build_settings['PRODUCT_BUNDLE_IDENTIFIER'] = ENV['ZIJ_APP_ID'] || c.build_settings['PRODUCT_BUNDLE_IDENTIFIER']
  c.build_settings['CODE_SIGN_ENTITLEMENTS'] = 'App/App.entitlements'   # Time Sensitive notifications (#71)
end

# ---- Live Activity (branch pending/live-activities, owner's approval pending): the widget extension «ZijLive» -------------
# Apple: Live Activities are drawn by a widget extension; the app starts them (ZijLivePlugin). The type both sides share,
# ZijPrayerAttributes.swift, is one file compiled into both targets. The extension is embedded in the app (PlugIns/ZijLive.appex).
live_dir = File.expand_path('../ios/App/ZijLive', __dir__)
if Dir.exist?(live_dir)
  app_id = target.build_configurations.first.build_settings['PRODUCT_BUNDLE_IDENTIFIER']
  ext = project.targets.find { |t| t.name == 'ZijLive' } ||
        project.new_target(:app_extension, 'ZijLive', :ios, '16.2', project.products_group, :swift)
  lgroup = project.main_group.children.find { |g| g.respond_to?(:path) && g.path == 'ZijLive' && g.isa == 'PBXGroup' } ||
           project.main_group.new_group('ZijLive', 'ZijLive')
  Dir[File.join(live_dir, '*.swift')].map { |f| File.basename(f) }.sort.each do |name|
    ref = lgroup.files.find { |f| f.path == name } || lgroup.new_reference(name)
    ext.source_build_phase.add_file_reference(ref, true)
  end
  lgroup.new_reference('Info.plist') unless lgroup.files.any? { |f| f.path == 'Info.plist' }
  attrs = group.files.find { |f| f.path == 'ZijPrayerAttributes.swift' } or abort 'ZijPrayerAttributes.swift is not in the App group'
  ext.source_build_phase.add_file_reference(attrs, true)
  ext.build_configurations.each do |c|
    s = c.build_settings
    s['PRODUCT_NAME'] = 'ZijLive'
    s['PRODUCT_BUNDLE_IDENTIFIER'] = "#{app_id}.ZijLive"
    s['INFOPLIST_FILE'] = 'ZijLive/Info.plist'
    s['GENERATE_INFOPLIST_FILE'] = 'NO'
    s['IPHONEOS_DEPLOYMENT_TARGET'] = '16.2'           # ActivityContent / Activity.request(attributes:content:pushType:) — iOS 16.2
    s['TARGETED_DEVICE_FAMILY'] = '1'
    s['SWIFT_VERSION'] = '5.0'
    s['MARKETING_VERSION'] = version                    # must equal the app's, or App Store Connect rejects the upload
    s['CURRENT_PROJECT_VERSION'] = build
    s['SKIP_INSTALL'] = 'YES'
    s['APPLICATION_EXTENSION_API_ONLY'] = 'YES'
    s['LD_RUNPATH_SEARCH_PATHS'] = ['$(inherited)', '@executable_path/Frameworks', '@executable_path/../../Frameworks']
  end
  target.add_dependency(ext) unless target.dependencies.any? { |d| d.target == ext }
  embed = target.copy_files_build_phases.find { |ph| ph.name == 'Embed Foundation Extensions' } ||
          target.new_copy_files_build_phase('Embed Foundation Extensions')
  embed.symbol_dst_subfolder_spec = :plug_ins
  unless embed.files_references.include?(ext.product_reference)
    bf = embed.add_file_reference(ext.product_reference, true)
    bf.settings = { 'ATTRIBUTES' => ['RemoveHeadersOnCopy'] }
  end
  puts "Xcode: widget extension ZijLive (#{app_id}.ZijLive, iOS 16.2+) embedded in App"
end

project.save
puts "Xcode: #{files.join(', ')} in App target; iPhone only; version #{version} (#{build}); entitlements App/App.entitlements"
