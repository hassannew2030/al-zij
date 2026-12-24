import Foundation
import Capacitor
import ActivityKit

/// Al-Zij — the prayer countdown on the Lock Screen and in the Dynamic Island (Live Activity). Branch pending/live-activities,
/// waiting for the owner's approval. Local only: no server, no push, nothing leaves the phone (the app's privacy rule).
/// Apple's rules this follows (ActivityKit documentation):
///   - an app starts a Live Activity only while it is in the foreground → the page calls start() when Al-Zij is open;
///   - a Live Activity is active at most 8 hours, then stays on the Lock Screen up to 4 more hours;
///   - the countdown itself runs on the phone without updates (Text(timerInterval:) in the extension);
///   - staleDate: at the adhan the system marks it stale and draws it again → it moves on to the iqamah countdown by itself.
/// JS: Capacitor.registerPlugin('ZijLive')
///   .available()          → { supported, enabled }   (enabled = the user has not turned Live Activities off in Settings)
///   .start(state)         → ends any Al-Zij activity and starts this one → { id }
///   .update(state)        → updates the running one (starts it if there is none) → { id }
///   .end()                → ends every Al-Zij activity at once
/// state = zij-live.js next().state: { prayer, name, fromAt, adhanAt, iqamaAt?, adhanLine, iqamaLine?, toAdhan, toIqama,
///          adhanNow, iqamaNow, brand, rtl, latinDigits, five: [{ prayer, name, at, time }] } — times in epoch milliseconds.
@objc(ZijLivePlugin)
public class ZijLivePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "ZijLivePlugin"
    public let jsName = "ZijLive"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "available", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "start", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "update", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "end", returnType: CAPPluginReturnPromise)
    ]

    @objc func available(_ call: CAPPluginCall) {
        if #available(iOS 16.2, *) {
            call.resolve(["supported": true, "enabled": ActivityAuthorizationInfo().areActivitiesEnabled])
        } else {
            call.resolve(["supported": false, "enabled": false])
        }
    }

    /* 24 Dec 2026 (Hassan's Lock Screen photo of 23 Dec: two identical Al-Zij activities). Opening the app could ask twice
       at the same moment; each call found no activity yet and each started one. Now every call waits its turn in one serial
       queue (ZijLiveQueue), and after any start or update only one Al-Zij activity is left — the rest are ended. */
    @objc func start(_ call: CAPPluginCall) {
        guard #available(iOS 16.2, *) else { call.reject("Live Activities need iOS 16.2"); return }
        guard let state = Self.state(from: call) else { call.reject("bad state"); return }
        Task { @MainActor in
            ZijLiveQueue.shared.run {
                await ZijLiveRunner.endAll()
                do { call.resolve(["id": try ZijLiveRunner.start(state)]) }
                catch { call.reject("start failed: \(error.localizedDescription)") }
                await ZijLiveRunner.keepOnlyOne()
            }
        }
    }

    @objc func update(_ call: CAPPluginCall) {
        guard #available(iOS 16.2, *) else { call.reject("Live Activities need iOS 16.2"); return }
        guard let state = Self.state(from: call) else { call.reject("bad state"); return }
        Task { @MainActor in
            ZijLiveQueue.shared.run {
                await ZijLiveRunner.keepOnlyOne()
                if let id = await ZijLiveRunner.update(state) { call.resolve(["id": id]); return }
                do { call.resolve(["id": try ZijLiveRunner.start(state)]) }
                catch { call.reject("start failed: \(error.localizedDescription)") }
            }
        }
    }

    @objc func end(_ call: CAPPluginCall) {
        guard #available(iOS 16.2, *) else { call.resolve(); return }
        Task { @MainActor in ZijLiveQueue.shared.run { await ZijLiveRunner.endAll(); call.resolve() } }
    }

    @available(iOS 16.1, *)
    static func state(from call: CAPPluginCall) -> ZijPrayerAttributes.ContentState? {
        let date = { (k: String) -> Date? in
            guard let ms = call.getDouble(k), ms.isFinite, ms > 0 else { return nil }
            return Date(timeIntervalSince1970: ms / 1000)
        }
        guard let prayer = call.getString("prayer"), let name = call.getString("name"),
              let adhanAt = date("adhanAt"), let fromAt = date("fromAt"),
              let adhanLine = call.getString("adhanLine") else { return nil }
        let five: [ZijPrayerAttributes.Slot] = (call.getArray("five") ?? []).compactMap { v in
            guard let o = v as? JSObject, let k = o["prayer"] as? String, let n = o["name"] as? String,
                  let t = o["time"] as? String, let ms = (o["at"] as? NSNumber)?.doubleValue else { return nil }
            return ZijPrayerAttributes.Slot(prayer: k, name: n, at: Date(timeIntervalSince1970: ms / 1000), time: t)
        }
        return ZijPrayerAttributes.ContentState(
            prayer: prayer, name: name, fromAt: fromAt, adhanAt: adhanAt, iqamaAt: date("iqamaAt"),
            adhanLine: adhanLine, iqamaLine: call.getString("iqamaLine"),
            toAdhan: call.getString("toAdhan") ?? "", toIqama: call.getString("toIqama") ?? "",
            adhanNow: call.getString("adhanNow") ?? "", iqamaNow: call.getString("iqamaNow") ?? "",
            brand: call.getString("brand") ?? "",
            rtl: call.getBool("rtl") ?? true, latinDigits: call.getBool("latinDigits") ?? false, five: five)
    }
}

@available(iOS 16.2, *)
enum ZijLiveRunner {
    /// the system redraws the activity at this moment: at the adhan (→ iqamah countdown), else at the iqamah
    static func staleDate(_ s: ZijPrayerAttributes.ContentState) -> Date {
        let now = Date()
        if s.adhanAt > now { return s.adhanAt }
        return s.iqamaAt ?? s.adhanAt
    }

    static func content(_ s: ZijPrayerAttributes.ContentState) -> ActivityContent<ZijPrayerAttributes.ContentState> {
        ActivityContent(state: s, staleDate: staleDate(s))
    }

    static func start(_ s: ZijPrayerAttributes.ContentState) throws -> String {
        // pushType nil: local only — no push token is made, nothing is sent anywhere
        let a = try Activity.request(attributes: ZijPrayerAttributes(), content: content(s), pushType: nil)
        return a.id
    }

    static func update(_ s: ZijPrayerAttributes.ContentState) async -> String? {
        guard let a = Activity<ZijPrayerAttributes>.activities.first(where: { $0.activityState == .active || $0.activityState == .stale })
        else { return nil }
        await a.update(content(s))
        return a.id
    }

    /// more than one Al-Zij activity alive (the duplicate of 23 Dec): keep one, end the others
    static func keepOnlyOne() async {
        let live = Activity<ZijPrayerAttributes>.activities.filter { $0.activityState == .active || $0.activityState == .stale }
        guard live.count > 1 else { return }
        for a in live.dropFirst() { await a.end(nil, dismissalPolicy: .immediate) }
    }

    static func endAll() async {
        for a in Activity<ZijPrayerAttributes>.activities {
            await a.end(nil, dismissalPolicy: .immediate)
        }
    }
}

/// One call at a time: start / update / end never overlap, so two calls can never each start their own activity.
/// (An actor would not do: it lets the next call in while the first one waits.) Each job waits for the one before it.
@MainActor final class ZijLiveQueue {
    static let shared = ZijLiveQueue()
    private var tail: Task<Void, Never>?
    func run(_ job: @escaping () async -> Void) {
        let before = tail
        tail = Task { await before?.value; await job() }
    }
}
