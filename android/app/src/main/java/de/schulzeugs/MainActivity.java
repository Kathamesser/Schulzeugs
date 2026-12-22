/*
 =====================================================================
  MainActivity.java – der einzige Bildschirm der Handy-App
 =====================================================================

  Was hier passiert:
    1. Ein WebView (ein eingebautes Browserfenster ohne Adressleiste) wird angezeigt.
    2. Python wird gestartet und führt android_start.starten() aus.
       Das startet die Flask-App aus main.py auf 127.0.0.1:5123 – also
       genau wie "python main.py" auf dem PC, nur eben auf dem Handy.
    3. Sobald der Server antwortet, öffnet der WebView http://127.0.0.1:5123/.

  Alles andere (Seiten, Datenbank, Noten) macht weiterhin der Python-Code.
 =====================================================================
*/
package de.schulzeugs;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.WindowInsets;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.net.InetSocketAddress;
import java.net.Socket;

public class MainActivity extends Activity {

    private static final String TAG = "Schulzeugs";
    private static final int PORT = 5123;
    private static final String START_URL = "http://127.0.0.1:" + PORT + "/";

    // "static": gilt für die ganze App, nicht nur für diesen Bildschirm.
    // So wird der Server nur EINMAL gestartet, auch wenn der Bildschirm neu aufgebaut wird.
    private static boolean serverGestartet = false;

    private static final int DATEI_AUSWAHL = 1;  // Kennnummer, um die Antwort der Dateiauswahl zu erkennen

    private WebView webView;

    // Hierüber bekommt der WebView die ausgewählte Datei (null = gerade keine Auswahl offen)
    private ValueCallback<Uri[]> dateiEmpfaenger;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // ---------- Oberfläche aufbauen ----------
        // Ein Rahmen (FrameLayout) um den WebView. Der Rahmen bekommt einen Innenabstand,
        // damit nichts unter der Statusleiste oben oder der Tastatur unten verschwindet.
        FrameLayout rahmen = new FrameLayout(this);
        rahmen.setBackgroundColor(0xFFD8A7B1);  // altrosa, wie die Statusleiste
        webView = new WebView(this);
        rahmen.addView(webView);
        setContentView(rahmen);

        if (Build.VERSION.SDK_INT >= 35) {
            // Ab Android 15 zeichnen Apps immer bis an den Rand – Abstand selbst ausrechnen.
            rahmen.setOnApplyWindowInsetsListener((ansicht, insets) -> {
                Insets r = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                ansicht.setPadding(r.left, r.top, r.right, r.bottom);
                return WindowInsets.CONSUMED;
            });
        }

        WebSettings einstellungen = webView.getSettings();
        einstellungen.setJavaScriptEnabled(true);   // für lernen.js, suche.js, loeschen.js
        einstellungen.setDomStorageEnabled(true);

        webView.setWebChromeClient(new WebChromeClient() {  // damit <dialog> & Co. normal funktionieren
            // <input type="file"> macht im WebView von allein nichts –
            // wir müssen die Dateiauswahl von Android selbst öffnen.
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> empfaenger,
                                             FileChooserParams parameter) {
                dateiAuswahlBeenden(null);  // falls noch eine alte Auswahl offen ist
                dateiEmpfaenger = empfaenger;
                Intent auswahl = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                auswahl.addCategory(Intent.CATEGORY_OPENABLE);
                auswahl.setType("*/*");  // alle Dateien, denn für .db kennt Android keinen eigenen Typ
                try {
                    startActivityForResult(auswahl, DATEI_AUSWAHL);
                } catch (ActivityNotFoundException keineDateiApp) {
                    Log.e(TAG, "Keine App zum Auswählen von Dateien gefunden", keineDateiApp);
                    dateiAuswahlBeenden(null);
                }
                return true;
            }
        });
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri ziel = request.getUrl();
                if ("127.0.0.1".equals(ziel.getHost())) {
                    return false;  // eigene Seiten: im WebView öffnen
                }
                // fremde Links (falls es mal welche gibt): im normalen Browser öffnen
                startActivity(new Intent(Intent.ACTION_VIEW, ziel));
                return true;
            }
        });

        // Ladeanzeige, bis Python und Flask bereit sind (dauert beim ersten Start ein paar Sekunden)
        webView.loadData(
                "<html><body style='background:#FBF7F4;color:#5E3B43;font-family:serif;"
                        + "display:flex;align-items:center;justify-content:center;height:90vh'>"
                        + "<p>Schulzeugs startet …</p></body></html>",
                "text/html; charset=utf-8", "UTF-8");

        // ---------- Zurück-Taste / Zurück-Geste ----------
        // Erst im WebView eine Seite zurück, erst auf der Startseite die App verlassen.
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::zurueck);
        }

        serverStarten();
        aufServerWartenUndLaden();
    }

    /** Startet Python und darin die Flask-App – in einem eigenen Thread, weil das nie "fertig" wird. */
    private void serverStarten() {
        if (serverGestartet) {
            return;
        }
        serverGestartet = true;

        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(this));
        }
        new Thread(() -> {
            try {
                Python.getInstance().getModule("android_start").callAttr("starten", PORT);
            } catch (Exception fehler) {
                Log.e(TAG, "Flask-Server ist abgestürzt", fehler);
                runOnUiThread(() -> webView.loadData(
                        "<p style='font-family:serif;padding:2em'>Fehler beim Starten:<br><pre>"
                                + fehler + "</pre></p>",
                        "text/html; charset=utf-8", "UTF-8"));
            }
        }, "flask-server").start();
    }

    /** Fragt alle 0,2 Sekunden nach, ob der Server schon antwortet, und lädt dann die Startseite. */
    private void aufServerWartenUndLaden() {
        new Thread(() -> {
            for (int versuch = 0; versuch < 300; versuch++) {  // höchstens etwa 60 Sekunden
                try (Socket s = new Socket()) {
                    s.connect(new InetSocketAddress("127.0.0.1", PORT), 200);
                    runOnUiThread(() -> webView.loadUrl(START_URL));
                    return;
                } catch (Exception nochNichtBereit) {
                    try {
                        Thread.sleep(200);
                    } catch (InterruptedException e) {
                        return;
                    }
                }
            }
            Log.e(TAG, "Server hat nicht rechtzeitig geantwortet");
        }, "warten-auf-server").start();
    }

    /** Wird von Android aufgerufen, wenn die Dateiauswahl geschlossen wurde. */
    @Override
    protected void onActivityResult(int kennnummer, int ergebnis, Intent daten) {
        super.onActivityResult(kennnummer, ergebnis, daten);
        if (kennnummer == DATEI_AUSWAHL) {
            // liefert null, wenn die Auswahl abgebrochen wurde
            dateiAuswahlBeenden(WebChromeClient.FileChooserParams.parseResult(ergebnis, daten));
        }
    }

    /**
     * Gibt dem WebView die ausgewählte Datei (oder null = nichts ausgewählt).
     * Er braucht IMMER eine Antwort, sonst öffnet sich die Dateiauswahl beim nächsten Mal nicht mehr.
     */
    private void dateiAuswahlBeenden(Uri[] dateien) {
        if (dateiEmpfaenger != null) {
            dateiEmpfaenger.onReceiveValue(dateien);
            dateiEmpfaenger = null;
        }
    }

    private void zurueck() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            finish();
        }
    }

    // Für Android-Versionen vor 13 (dort gibt es den neuen Zurück-Mechanismus noch nicht)
    // (super.onBackPressed() rufen wir absichtlich nicht auf – zurueck() ruft selbst finish() auf.)
    @Override
    @SuppressWarnings("deprecation")
    @SuppressLint("MissingSuperCall")
    public void onBackPressed() {
        zurueck();
    }
}
