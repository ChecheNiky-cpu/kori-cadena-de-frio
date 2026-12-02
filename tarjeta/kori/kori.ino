#include <WiFiS3.h>
#include "arduino_secrets.h"

const int PIN_TEMP = A0;    // TMP36
const int PIN_ALARMA = 8;   // LED o buzzer

WiFiServer server(80);
float tMin = 2, tMax = 5;
bool alarma = false;
unsigned long silenciadaHasta = 0;

float leerTemp() { return (analogRead(PIN_TEMP) * 5.0 / 1023.0 - 0.5) * 100.0; }

String param(const String& req, const String& key) {
  int i = req.indexOf(key + "=");
  if (i < 0) return "";
  int s = i + key.length() + 1;
  int e = req.indexOf('&', s);
  int sp = req.indexOf(' ', s);
  if (e < 0 || (sp >= 0 && sp < e)) e = sp;
  return req.substring(s, e);
}

void responder(WiFiClient& c, int code, const String& body) {
  c.print("HTTP/1.1 "); c.println(code);
  c.println("Content-Type: application/json");
  c.println("Connection: close");
  c.println();
  c.println(body);
}

String estado(float t) {
  return "{\"temp\":" + String(t, 1) + ",\"alarma\":" + (alarma ? "true" : "false") +
         ",\"min\":" + String(tMin, 1) + ",\"max\":" + String(tMax, 1) + "}";
}

void setup() {
  Serial.begin(9600);
  pinMode(PIN_ALARMA, OUTPUT);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(500);
  server.begin();
  Serial.print("IP de la tarjeta: "); Serial.println(WiFi.localIP());  // va en ARDUINO_URL del intermediario
}

void loop() {
  float t = leerTemp();
  bool fuera = t < tMin || t > tMax;
  if (!fuera) alarma = false;
  else if (millis() >= silenciadaHasta) alarma = true;
  digitalWrite(PIN_ALARMA, alarma);

  WiFiClient c = server.available();
  if (!c) return;
  c.setTimeout(500);
  String req = c.readStringUntil('\r');
  bool ok = false;
  while (c.connected()) {                       // cabeceras
    String h = c.readStringUntil('\n'); h.trim();
    if (h.length() == 0) break;
    if (h.startsWith("X-Token:")) { h = h.substring(8); h.trim(); ok = (h == KORI_TOKEN); }
  }
  if (!ok) { responder(c, 401, "{\"error\":\"no autorizado\"}"); c.stop(); return; }

  if (req.indexOf("GET /estado") >= 0) {
    responder(c, 200, estado(t));
  } else if (req.indexOf("GET /rango") >= 0) {
    float mn = param(req, "min").toFloat(), mx = param(req, "max").toFloat();
    if (mn < -40 || mx > 125 || mn >= mx) responder(c, 400, "{\"error\":\"rango invalido\"}");
    else { tMin = mn; tMax = mx; responder(c, 200, estado(t)); }
  } else if (req.indexOf("GET /alarma") >= 0) {
    alarma = false; silenciadaHasta = millis() + 600000UL;   // silencio 10 min
    responder(c, 200, estado(t));
  } else {
    responder(c, 404, "{\"error\":\"no existe\"}");
  }
  c.stop();
}
