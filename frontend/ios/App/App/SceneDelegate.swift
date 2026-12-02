import UIKit
import Capacitor

class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options connectionOptions: UIScene.ConnectionOptions) {
        guard let windowScene = scene as? UIWindowScene else { return }

        window = UIWindow(windowScene: windowScene)
        window?.rootViewController = OchorusBridgeViewController()
        window?.makeKeyAndVisible()

        SceneDelegateProxy.shared.scene(scene, willConnectTo: session, options: connectionOptions)
    }

    func scene(_ scene: UIScene, openURLContexts URLContexts: Set<UIOpenURLContext>) {
        SceneDelegateProxy.shared.scene(scene, openURLContexts: URLContexts)
    }

    func scene(_ scene: UIScene, continue userActivity: NSUserActivity) {
        SceneDelegateProxy.shared.scene(scene, continue: userActivity)
    }
}

/// The reader's web view, with Safari's edge swipes: from the left edge back,
/// from the right edge forward, through the reader's own page history. An
/// installed app has no browser Back button, and this is the gesture iPad and
/// iPhone people try first (app-navigation ideas, 2026-11-30). Same file as the
/// scene delegate so the Xcode project needs no new entry.
///
/// Off on the reading surfaces (a chapter, a sermon), whose own swipes turn
/// the page: the web view's URL follows the reader's client-side navigation,
/// so it is watched and the gesture switched per page. Keep the pattern in
/// step with READER_ROUTE_IDS in src/lib/readerRoutes.ts.
class OchorusBridgeViewController: CAPBridgeViewController {
    private var urlObservation: NSKeyValueObservation?
    private static let readerPath = try! NSRegularExpression(
        pattern: "^(/[a-z]{2,3}(-[A-Za-z]+)?)?/(books/[^/]+/(modern/)?[0-9]+|sermons/[^/]+)/?$"
    )

    override func capacitorDidLoad() {
        super.capacitorDidLoad()
        guard let webView = webView else { return }
        webView.allowsBackForwardNavigationGestures = true
        urlObservation = webView.observe(\.url, options: [.new]) { view, _ in
            let path = view.url?.path ?? ""
            let range = NSRange(path.startIndex..., in: path)
            let reading = Self.readerPath.firstMatch(in: path, range: range) != nil
            view.allowsBackForwardNavigationGestures = !reading
        }
    }
}
