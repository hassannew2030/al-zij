import Foundation
import ActivityKit

/// Al-Zij — what the prayer Live Activity carries (branch pending/live-activities, waiting for the owner's approval).
/// This one file is compiled into BOTH targets: the app (ZijLivePlugin starts / updates / ends the activity) and the widget
/// extension ZijLive (draws it on the Lock Screen and in the Dynamic Island). ActivityKit matches them by this type.
/// Every word arrives already written by the page (app/www-src/zij-live.js), in the user's language and digits, so the
/// extension has no wording of its own. Apple: static + dynamic data together must stay under 4 KB (this is well under 1 KB).
@available(iOS 16.1, *)
public struct ZijPrayerAttributes: ActivityAttributes {
    /// one of the day's five prayers, for the row on the Lock Screen (owner, 23 Dec 2026: the five + the countdown)
    public struct Slot: Codable, Hashable {
        public var prayer: String          // fajr … isha
        public var name: String            // «الفجر» … («الجمعة» on Friday)
        public var at: Date                // its adhan
        public var time: String            // «٠٣:٢٦» (no ص / م: five must fit across the Lock Screen)
    }
    public struct ContentState: Codable, Hashable {
        public var prayer: String          // fajr | dhuhr | asr | maghrib | isha
        public var name: String            // «العصر» / «الجمعة» / "Asr"
        public var fromAt: Date            // where the ring starts (the previous prayer)
        public var adhanAt: Date
        public var iqamaAt: Date?          // nil: the iqamah is not shown
        public var adhanLine: String       // «الأذان ٠٣:٢٥ م»
        public var iqamaLine: String?      // «الإقامة ٠٣:٤٥ م»
        public var toAdhan: String         // «الأذان بعد»
        public var toIqama: String         // «الإقامة بعد»
        public var adhanNow: String        // «حان وقت الأذان»
        public var iqamaNow: String        // «حان وقت الإقامة»
        public var brand: String           // «الزّيج»
        public var rtl: Bool
        public var latinDigits: Bool
        public var five: [Slot]            // the five prayers of the next prayer's day, in order

        /// the moment this event is over: the iqamah if shown, else the adhan
        public var endAt: Date { iqamaAt ?? adhanAt }
    }
    public init() {}
}
