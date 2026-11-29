import Foundation
import UIKit
import CoreLocation
import Capacitor

/// Al-Zij — place names from Apple's own map service, on the iPhone (table #98, 25 Nov 2026).
/// The page used to ask OpenStreetMap / BigDataCloud for the city and district; in the app, zij-privacy.js answers those
/// requests with this plugin instead, so the coordinates go to Apple only (the system service every iPhone app uses for addresses).
/// JS: Capacitor.registerPlugin('ZijGeocoder').reverse({ lat, lon, lang }) → { city, hood, subAdmin, admin, country, countryCode }
///     .forward({ q, lang }) → { results: [{ name, city, admin, country, countryCode, lat, lon, tz }] }   (a city by name, 25 Nov, option أ)
///     .openSettings()       → opens the app's own page in the iPhone's Settings («اسمح بالموقع»)
///     .position({ high, timeout, maxAge }) → { lat, lon, accuracy, altitude, altitudeAccuracy, timestamp }   (#123)
///     .locationStatus()     → { status: 'granted' | 'denied' | 'prompt' }                                        (#123)
/// #123 (29 Nov 2026): the page's location comes from the iPhone itself (CLLocationManager) — zij-privacy.js puts it behind
/// navigator.geolocation — so the only permission window is the app's own, named «الزيج». The web view's own geolocation asked a
/// second time, as «localhost», and asked again after a day.
@objc(ZijGeocoderPlugin)
public class ZijGeocoderPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "ZijGeocoderPlugin"
    public let jsName = "ZijGeocoder"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "reverse", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "forward", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openSettings", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "position", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "locationStatus", returnType: CAPPluginReturnPromise)
    ]

    /// one location request at a time each; kept here until it answers (CLLocationManager must stay alive until then)
    private var fixes: [ObjectIdentifier: ZijOneFix] = [:]

    @objc func position(_ call: CAPPluginCall) {
        let high = call.getBool("high") ?? false
        let timeoutMs = max(1000.0, call.getDouble("timeout") ?? 30000)
        let maxAgeMs = max(0.0, call.getDouble("maxAge") ?? 0)
        DispatchQueue.main.async {
            let fix = ZijOneFix(call: call, high: high, maxAgeMs: maxAgeMs)
            let id = ObjectIdentifier(fix)
            self.fixes[id] = fix
            fix.onFinish = { [weak self] in
                DispatchQueue.main.async { self?.fixes[id] = nil }
            }
            fix.start()
            DispatchQueue.main.asyncAfter(deadline: .now() + timeoutMs / 1000.0) { fix.timeout() }
        }
    }

    @objc func locationStatus(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            let status: String
            switch CLLocationManager().authorizationStatus {
            case .notDetermined: status = "prompt"
            case .denied, .restricted: status = "denied"
            default: status = "granted"
            }
            call.resolve(["status": status])
        }
    }

    @objc func reverse(_ call: CAPPluginCall) {
        guard let lat = call.getDouble("lat"), let lon = call.getDouble("lon"),
              abs(lat) <= 90, abs(lon) <= 180 else {
            call.reject("lat and lon are required")
            return
        }
        let lang = call.getString("lang") ?? "ar"
        let place = CLLocation(latitude: lat, longitude: lon)
        // one geocoder per request: Apple allows one request at a time on each instance
        let geocoder = CLGeocoder()
        geocoder.reverseGeocodeLocation(place, preferredLocale: Locale(identifier: lang)) { marks, error in
            if let error = error {
                call.reject(error.localizedDescription)
                return
            }
            guard let p = marks?.first else {
                call.resolve([:])
                return
            }
            call.resolve([
                "city": p.locality ?? "",
                "hood": p.subLocality ?? "",
                "subAdmin": p.subAdministrativeArea ?? "",
                "admin": p.administrativeArea ?? "",
                "country": p.country ?? "",
                "countryCode": p.isoCountryCode ?? ""
            ])
        }
    }

    /// A city by its name, from Apple's map service — instead of Open-Meteo's city search, so no third party sees what is typed.
    @objc func forward(_ call: CAPPluginCall) {
        let q = (call.getString("q") ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        guard q.count >= 2 else {
            call.resolve(["results": [] as [Any]])
            return
        }
        let lang = call.getString("lang") ?? "ar"
        let geocoder = CLGeocoder()
        geocoder.geocodeAddressString(q, in: nil, preferredLocale: Locale(identifier: lang)) { marks, error in
            if let e = error as? CLError, e.code == .geocodeFoundNoResult {
                call.resolve(["results": [] as [Any]])
                return
            }
            if let error = error {
                call.reject(error.localizedDescription)
                return
            }
            var out: [[String: Any]] = []
            for p in marks ?? [] {
                guard let loc = p.location else { continue }
                out.append([
                    "name": p.name ?? p.locality ?? "",
                    "city": p.locality ?? "",
                    "admin": p.administrativeArea ?? "",
                    "country": p.country ?? "",
                    "countryCode": p.isoCountryCode ?? "",
                    "lat": loc.coordinate.latitude,
                    "lon": loc.coordinate.longitude,
                    "tz": p.timeZone?.identifier ?? ""
                ])
            }
            call.resolve(["results": out])
        }
    }

    /// «اسمح بالموقع»: the app's own page in Settings, where Location can be turned on.
    @objc func openSettings(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            guard let url = URL(string: UIApplication.openSettingsURLString) else {
                call.reject("no Settings address")
                return
            }
            UIApplication.shared.open(url, options: [:]) { ok in
                if ok { call.resolve() } else { call.reject("Settings did not open") }
            }
        }
    }
}

/// One answer for navigator.geolocation (#123): asks for the permission if it was never asked (the app's own window, with the
/// reason written in Info.plist), uses a recent enough known position, or asks the iPhone for one. Codes as the web's:
/// 1 = permission refused, 2 = position unavailable, 3 = timeout.
final class ZijOneFix: NSObject, CLLocationManagerDelegate {
    let manager = CLLocationManager()
    let call: CAPPluginCall
    let maxAgeMs: Double
    var onFinish: (() -> Void)?
    private var done = false

    init(call: CAPPluginCall, high: Bool, maxAgeMs: Double) {
        self.call = call
        self.maxAgeMs = maxAgeMs
        super.init()
        manager.delegate = self
        manager.desiredAccuracy = high ? kCLLocationAccuracyBest : kCLLocationAccuracyHundredMeters
    }

    func start() {
        switch manager.authorizationStatus {
        case .notDetermined: manager.requestWhenInUseAuthorization()   // the answer arrives in locationManagerDidChangeAuthorization
        case .denied, .restricted: fail("permission denied", code: "1")
        default: fetch()
        }
    }

    private func fetch() {
        if maxAgeMs > 0, let l = manager.location, l.horizontalAccuracy >= 0,
           -l.timestamp.timeIntervalSinceNow * 1000.0 <= maxAgeMs {
            succeed(l)
            return
        }
        manager.requestLocation()
    }

    func locationManagerDidChangeAuthorization(_ m: CLLocationManager) {
        if done { return }
        switch m.authorizationStatus {
        case .notDetermined: return
        case .denied, .restricted: fail("permission denied", code: "1")
        default: fetch()
        }
    }

    func locationManager(_ m: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        if let l = locations.last { succeed(l) }
    }

    func locationManager(_ m: CLLocationManager, didFailWithError error: Error) {
        if let e = error as? CLError, e.code == .denied { fail("permission denied", code: "1"); return }
        fail(error.localizedDescription, code: "2")
    }

    func timeout() { fail("timeout", code: "3") }

    private func succeed(_ l: CLLocation) {
        if done { return }
        done = true
        call.resolve([
            "lat": l.coordinate.latitude,
            "lon": l.coordinate.longitude,
            "accuracy": l.horizontalAccuracy,
            "altitude": l.altitude,
            "altitudeAccuracy": l.verticalAccuracy,
            "timestamp": l.timestamp.timeIntervalSince1970 * 1000.0
        ])
        finish()
    }

    private func fail(_ message: String, code: String) {
        if done { return }
        done = true
        call.reject(message, code)
        finish()
    }

    private func finish() {
        manager.delegate = nil
        onFinish?()
    }
}
