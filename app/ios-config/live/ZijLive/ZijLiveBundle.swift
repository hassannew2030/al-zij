import WidgetKit
import SwiftUI

/// Al-Zij — the widget extension «ZijLive». It holds only the prayer Live Activity (no Home Screen widget).
/// Branch pending/live-activities, waiting for the owner's approval.
@main
struct ZijLiveBundle: WidgetBundle {
    var body: some Widget {
        ZijPrayerLiveActivity()
    }
}
