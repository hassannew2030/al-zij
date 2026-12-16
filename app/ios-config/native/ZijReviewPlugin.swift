import Foundation
import UIKit
import StoreKit
import Capacitor

/// Al-Zij — Apple's own rating window (17 Dec 2026, Hassan: the rating card «إن نفعك تطبيق الزيج، فقيّمه في App Store»).
/// App Store Review Guideline 5.6.1: apps must use Apple's API to ask for a rating — no review prompt of our own.
/// Apple decides whether the window actually appears (at most three times a year per person; never in TestFlight).
/// JS: Capacitor.registerPlugin('ZijReview').request() → resolves at once (Apple does not say whether it was shown)
@objc(ZijReviewPlugin)
public class ZijReviewPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "ZijReviewPlugin"
    public let jsName = "ZijReview"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "request", returnType: CAPPluginReturnPromise)
    ]

    @objc func request(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            let scene = UIApplication.shared.connectedScenes
                .first { $0.activationState == .foregroundActive } as? UIWindowScene
            guard let scene = scene else { call.reject("no active window"); return }
            if #available(iOS 16.0, *) {
                AppStore.requestReview(in: scene)
            } else {
                SKStoreReviewController.requestReview(in: scene)
            }
            call.resolve()
        }
    }
}
