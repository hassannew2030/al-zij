import Foundation
import AVFoundation
import MediaPlayer
import Capacitor

/// Al-Zij — the muezzin's adhan through the iPhone's own player (store build review, item ب٣, 9 Dec 2026).
/// The page played the adhan with Web Audio inside the web view; iOS stops that when the screen locks. This player keeps
/// playing with the screen locked (Info.plist UIBackgroundModes = audio), and shows «الأذان» on the lock screen with a stop button.
/// It plays only what the user started: a tap on the adhan notification, or «جرّب» in the alerts. The audio session is active only
/// while the adhan plays, and is released when it ends or is stopped, so other apps' sound comes back.
/// JS: Capacitor.registerPlugin('ZijAudio').play({ path: 'audio/adhan-salahuddin.mp3', title: 'الأذان' }) → resolves when it starts
///     .stop()  → stops it
///     listener 'ended' → { reason: 'finished' | 'stopped' | 'interrupted' }
/// The path is a file bundled in the app (www → App/public); a missing file rejects, and the page falls back to Web Audio.
@objc(ZijAudioPlugin)
public class ZijAudioPlugin: CAPPlugin, CAPBridgedPlugin, AVAudioPlayerDelegate {
    public let identifier = "ZijAudioPlugin"
    public let jsName = "ZijAudio"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "play", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "stop", returnType: CAPPluginReturnPromise)
    ]

    private var player: AVAudioPlayer?
    private var commandsReady = false

    @objc func play(_ call: CAPPluginCall) {
        let rel = (call.getString("path") ?? "").trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        let title = call.getString("title") ?? "الأذان"
        guard !rel.isEmpty, !rel.contains(".."), rel.hasPrefix("audio/") else { call.reject("bad path"); return }
        let url = Bundle.main.bundleURL.appendingPathComponent("public").appendingPathComponent(rel)
        guard FileManager.default.fileExists(atPath: url.path) else { call.reject("not in the app: " + rel); return }
        DispatchQueue.main.async {
            self.finish(reason: "stopped", notify: self.player != nil)
            do {
                let session = AVAudioSession.sharedInstance()
                try session.setCategory(.playback, mode: .default, options: [])
                try session.setActive(true)
                let p = try AVAudioPlayer(contentsOf: url)
                p.delegate = self
                p.prepareToPlay()
                guard p.play() else { throw NSError(domain: "ZijAudio", code: 1, userInfo: [NSLocalizedDescriptionKey: "play() refused"]) }
                self.player = p
                self.lockScreen(title: title, duration: p.duration)
                NotificationCenter.default.addObserver(self, selector: #selector(self.interrupted(_:)),
                                                       name: AVAudioSession.interruptionNotification, object: session)
                call.resolve(["duration": p.duration])
            } catch {
                self.release()
                call.reject("could not play: " + error.localizedDescription)
            }
        }
    }

    @objc func stop(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            self.finish(reason: "stopped", notify: self.player != nil)
            call.resolve()
        }
    }

    public func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        DispatchQueue.main.async { self.finish(reason: "finished", notify: true) }
    }

    @objc private func interrupted(_ note: Notification) {
        guard let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
              AVAudioSession.InterruptionType(rawValue: raw) == .began else { return }
        DispatchQueue.main.async { self.finish(reason: "interrupted", notify: true) }   // a phone call: the adhan stops, it does not resume
    }

    private func finish(reason: String, notify: Bool) {
        player?.delegate = nil
        player?.stop()
        player = nil
        release()
        if notify { notifyListeners("ended", data: ["reason": reason]) }
    }

    /// the session is given back as soon as the adhan is over, so the app holds no audio in the background
    private func release() {
        NotificationCenter.default.removeObserver(self, name: AVAudioSession.interruptionNotification, object: nil)
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }

    /// the lock screen shows «الأذان — الزّيج» with a pause (stop) button
    private func lockScreen(title: String, duration: TimeInterval) {
        MPNowPlayingInfoCenter.default().nowPlayingInfo = [
            MPMediaItemPropertyTitle: title,
            MPMediaItemPropertyArtist: "الزّيج",
            MPMediaItemPropertyPlaybackDuration: duration,
            MPNowPlayingInfoPropertyElapsedPlaybackTime: 0,
            MPNowPlayingInfoPropertyPlaybackRate: 1.0
        ]
        guard !commandsReady else { return }
        commandsReady = true
        let c = MPRemoteCommandCenter.shared()
        for cmd in [c.pauseCommand, c.stopCommand, c.togglePlayPauseCommand] {
            cmd.isEnabled = true
            cmd.addTarget { [weak self] _ in
                DispatchQueue.main.async { self?.finish(reason: "stopped", notify: true) }
                return .success
            }
        }
        c.playCommand.isEnabled = false
        c.nextTrackCommand.isEnabled = false
        c.previousTrackCommand.isEnabled = false
    }
}
