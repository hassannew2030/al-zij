import ActivityKit
import WidgetKit
import SwiftUI

/// Al-Zij — how the prayer countdown looks on the Lock Screen and in the Dynamic Island.
/// The design is the mockup in /tmp/la (owner's approval pending). Colours are the app's: navy background, gold text.
/// The countdown runs by itself (Text(timerInterval:) and ProgressView(timerInterval:)); the app does not wake to update it.
/// The view is drawn again at start, at every update from the app, and once at the stale date (the adhan) → phase() moves on.
/// No bell symbol anywhere (owner's rule).
/// Not done yet: the narrow Dynamic Island (isDynamicIslandLimitedInWidth) — that value exists only from iOS 27 (Xcode 27 SDK).

private let zijNavy = Color(red: 0x0b / 255, green: 0x12 / 255, blue: 0x24 / 255)
private let zijGold = Color(red: 0xe8 / 255, green: 0xc9 / 255, blue: 0x83 / 255)
private let zijInk  = Color(red: 0xcf / 255, green: 0xc4 / 255, blue: 0xa4 / 255)
private let zijDim  = Color(red: 0x8a / 255, green: 0x85 / 255, blue: 0x70 / 255)

private enum Phase { case adhan, iqama, done }

private extension ZijPrayerAttributes.ContentState {
    func phase(_ now: Date = Date()) -> Phase {
        if now < adhanAt { return .adhan }
        if let iq = iqamaAt, now < iq { return .iqama }
        return .done
    }
    /// what the countdown runs to
    func target(_ p: Phase) -> Date { p == .iqama ? (iqamaAt ?? adhanAt) : p == .adhan ? adhanAt : endAt }
    /// where the ring starts
    func ringFrom(_ p: Phase) -> Date { p == .iqama ? adhanAt : fromAt }
    func label(_ p: Phase) -> String {
        switch p {
        case .adhan: return toAdhan
        case .iqama: return toIqama
        case .done: return iqamaAt != nil ? iqamaNow : adhanNow
        }
    }
    var locale: Locale { Locale(identifier: latinDigits ? (rtl ? "ar@numbers=latn" : "en") : "ar") }
    var direction: LayoutDirection { rtl ? .rightToLeft : .leftToRight }
}

/// countdown text, never with an empty range (a range that ends before it starts would crash the view)
private struct Countdown: View {
    let to: Date
    var body: some View {
        let now = Date()
        Text(timerInterval: min(now, to)...to, countsDown: true, showsHours: true)
            .monospacedDigit()
    }
}

private struct Ring: View {
    let from: Date, to: Date
    var body: some View {
        ProgressView(timerInterval: min(from, to)...to, countsDown: true) { EmptyView() } currentValueLabel: { EmptyView() }
            .progressViewStyle(.circular)
            .tint(zijGold)
    }
}

private struct Bar: View {
    let from: Date, to: Date
    var body: some View {
        ProgressView(timerInterval: min(from, to)...to, countsDown: false) { EmptyView() } currentValueLabel: { EmptyView() }
            .progressViewStyle(.linear)
            .tint(zijGold)
    }
}

/// Lock Screen (and the banner on iPhones without the Dynamic Island, and StandBy)
private struct LockView: View {
    let s: ZijPrayerAttributes.ContentState
    let stale: Bool          // read so the view is drawn again at the stale date
    var body: some View {
        let p = s.phase()
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .center) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(s.brand).font(.caption2.weight(.semibold)).foregroundColor(zijDim)
                    Text(s.name).font(.title2.weight(.bold)).foregroundColor(zijGold)
                    Text(s.adhanLine).font(.subheadline.weight(.medium)).foregroundColor(p == .adhan ? zijInk : zijDim)
                    if let iq = s.iqamaLine {
                        Text(iq).font(.subheadline.weight(.medium)).foregroundColor(p == .iqama ? zijInk : zijDim)
                    }
                }
                Spacer(minLength: 8)
                VStack(alignment: .trailing, spacing: 2) {
                    Text(s.label(p)).font(.caption.weight(.semibold)).foregroundColor(zijDim)
                    if p == .done {
                        Text(s.name).font(.title.weight(.semibold)).foregroundColor(zijGold)
                    } else {
                        Countdown(to: s.target(p))
                            .font(.system(size: 34, weight: .semibold))
                            .foregroundColor(zijGold)
                            .multilineTextAlignment(.trailing)
                            .frame(maxWidth: 150, alignment: .trailing)
                    }
                }
            }
            if p != .done { Bar(from: s.ringFrom(p), to: s.target(p)).frame(height: 4) }
        }
        .padding(14)                                   // HIG: standard Lock Screen margin 14 pt
        .environment(\.layoutDirection, s.direction)
        .environment(\.locale, s.locale)
    }
}

struct ZijPrayerLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: ZijPrayerAttributes.self) { context in
            LockView(s: context.state, stale: context.isStale)
                .activityBackgroundTint(zijNavy)
                .activitySystemActionForegroundColor(zijGold)
        } dynamicIsland: { context in
            let s = context.state
            let p = s.phase()
            return DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(s.name).font(.title3.weight(.bold)).foregroundColor(zijGold)
                        Text(s.adhanLine).font(.caption.weight(.medium)).foregroundColor(zijInk)
                    }
                    .environment(\.layoutDirection, s.direction).environment(\.locale, s.locale)
                }
                DynamicIslandExpandedRegion(.trailing) {
                    VStack(alignment: .trailing, spacing: 2) {
                        Text(s.label(p)).font(.caption2.weight(.semibold)).foregroundColor(zijDim)
                        if p != .done {
                            Countdown(to: s.target(p)).font(.title3.weight(.semibold)).foregroundColor(zijGold)
                                .multilineTextAlignment(.trailing).frame(maxWidth: 110, alignment: .trailing)
                        }
                    }
                    .environment(\.layoutDirection, s.direction).environment(\.locale, s.locale)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    VStack(spacing: 6) {
                        if p != .done { Bar(from: s.ringFrom(p), to: s.target(p)).frame(height: 4) }
                        if let iq = s.iqamaLine {
                            Text(iq).font(.caption.weight(.medium)).foregroundColor(p == .iqama ? zijInk : zijDim)
                                .frame(maxWidth: .infinity, alignment: .leading)
                        }
                    }
                    .environment(\.layoutDirection, s.direction).environment(\.locale, s.locale)
                }
            } compactLeading: {
                Text(s.name).font(.caption.weight(.bold)).foregroundColor(zijGold)
            } compactTrailing: {
                Countdown(to: s.target(p)).font(.caption.weight(.semibold)).foregroundColor(zijGold)
                    .multilineTextAlignment(.trailing).frame(maxWidth: 52)
                    .environment(\.locale, s.locale)
            } minimal: {
                Ring(from: s.ringFrom(p), to: s.target(p))
            }
            .keylineTint(zijGold)
        }
    }
}
