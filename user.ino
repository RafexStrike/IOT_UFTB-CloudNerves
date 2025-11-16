#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <NewPing.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

// ---------- Hardware Pins ----------
#define TRIG 5
#define ECHO 18
#define MAX_DISTANCE 200
#define LDR_PIN 34
#define BUTTON 19
#define BUZZER 23
#define RED_LED 25
#define YELLOW_LED 26
#define GREEN_LED 27

// ---------- Wi-Fi & Firebase ----------
const char* ssid = "Galaxy A30s";       
const char* password = "112233445";     
const char* realtimeDB = "https://areas-e351c-default-rtdb.firebaseio.com/";
const char* firestoreURL = "https://firestore.googleapis.com/v1/projects/areas-e351c/databases/(default)/documents/rides";
const char* bearerToken = "duB5eVdfOCgpOSzybAqVrkQ0ozBajIXscELWxNTD"; // legacy token
const String boothId = "booth_1";
const String destination = "Pahartoli";


// ---------- Objects ----------
NewPing sonar(TRIG, ECHO, MAX_DISTANCE);
Adafruit_SSD1306 display(128, 64, &Wire, -1);
String rideId = "";

// ---------- Function Prototypes ----------
void vTaskUserBooth(void* pvParameters);
bool verifyPresence();
bool verifyPrivilege();
bool waitForButton();
void sendRideRequest();
void waitForPickup();
void storeFinalRideToFirestore();
void rejectPrivilege();
void resetSystem();
void displayMessage(String msg);

// ---------- Setup ----------
void setup() {
  Serial.begin(115200);

  pinMode(LDR_PIN, INPUT);
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(BUZZER, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);

  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay(); display.display();
  displayMessage("Connecting to WiFi...");

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500); Serial.print(".");
  }
  Serial.println("WiFi connected");
  displayMessage("Stand on block\nto request ride");

  // Create FreeRTOS Task
  xTaskCreatePinnedToCore(vTaskUserBooth, "UserBoothTask", 8192, NULL, 1, NULL, 0);
}

// ---------- Loop ----------
void loop() {
  // All tasks are handled in FreeRTOS
}

// ---------- FreeRTOS Task ----------
void vTaskUserBooth(void* pvParameters) {
  for(;;) {
    if (verifyPresence()) {
      if (verifyPrivilege()) {
        if (waitForButton()) {
          sendRideRequest();
          waitForPickup();
          storeFinalRideToFirestore();
        }
      } else {
        rejectPrivilege();
      }
      resetSystem();
    }
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

// ---------- Verification & Ride Functions ----------
bool verifyPresence() {
  float distance = sonar.ping_cm();
  Serial.print("Distance (cm): "); Serial.println(distance);
  if (distance > 0 && distance <= 10.0) {
    vTaskDelay(pdMS_TO_TICKS(3200));
    return true;
  }
  return false;
}

bool verifyPrivilege() {
  int ldrValue = analogRead(LDR_PIN);
  Serial.print("LDR Value: "); Serial.println(ldrValue);
  displayMessage("User detected\nVerifying privilege...");
  vTaskDelay(pdMS_TO_TICKS(1000));
  return ldrValue < 500;
}

bool waitForButton() {
  displayMessage("Privilege confirmed\nPress button");
  unsigned long startTime = millis();
  while (digitalRead(BUTTON) == HIGH) {
    if (millis() - startTime > 10000) return false; // 10 sec button wait timeout
    vTaskDelay(pdMS_TO_TICKS(100));
  }
  digitalWrite(BUZZER, HIGH); vTaskDelay(pdMS_TO_TICKS(200)); digitalWrite(BUZZER, LOW);
  return true;
}

void sendRideRequest() {
  displayMessage("Request sent\nWaiting for puller...");
  digitalWrite(YELLOW_LED, HIGH);

  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    String url = String(realtimeDB) + "/rides.json";
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    StaticJsonDocument<256> doc;
    doc["booth_id"] = boothId;
    doc["status"] = "requested";
    doc["timestamp"] = millis();
    doc["destination"] = destination;

    String requestBody;
    serializeJson(doc, requestBody);
    int httpResponseCode = http.POST(requestBody);

    if (httpResponseCode == 200) {
      String response = http.getString();
      StaticJsonDocument<256> resDoc;
      deserializeJson(resDoc, response);
      rideId = resDoc["name"].as<String>();
      Serial.println("Ride ID: " + rideId);
    } else {
      Serial.println("Firebase POST failed");
    }
    http.end();
  }

  vTaskDelay(pdMS_TO_TICKS(5000));
  digitalWrite(YELLOW_LED, LOW);
  displayMessage("Offer received\nRickshaw arriving");
}

void waitForPickup() {
  displayMessage("Waiting for pickup...");
  bool pickedUp = false;
  unsigned long startTime = millis();
  const unsigned long pickupTimeout = 60000; // 60 seconds pickup timeout

  while (millis() - startTime < pickupTimeout) {
    if (WiFi.status() == WL_CONNECTED && rideId != "") {
      HTTPClient http;
      String url = String(realtimeDB) + "/rides/" + rideId + "/status.json";
      http.begin(url);
      int httpCode = http.GET();

      if (httpCode == 200) {
        String payload = http.getString();
        Serial.println("Status: " + payload);
        if (payload.indexOf("picked_up") >= 0 || payload.indexOf("completed") >= 0) {
          pickedUp = true;
          break;
        }
      }
      http.end();
    }
    vTaskDelay(pdMS_TO_TICKS(1000));
  }

  if (pickedUp) {
    digitalWrite(GREEN_LED, HIGH);
    displayMessage("Pickup confirmed\nEnjoy your ride");
    vTaskDelay(pdMS_TO_TICKS(5000));
    digitalWrite(GREEN_LED, LOW);
  } else {
    displayMessage("Pickup timeout\nTry again");
  }
}

void storeFinalRideToFirestore() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(firestoreURL);
    http.addHeader("Authorization", "Bearer " + String(bearerToken));
    http.addHeader("Content-Type", "application/json");

    StaticJsonDocument<512> doc;
    doc["fields"]["booth_id"]["stringValue"] = boothId;
    doc["fields"]["status"]["stringValue"] = "completed";
    doc["fields"]["destination"]["stringValue"] = destination;
    doc["fields"]["timestamp"]["integerValue"] = millis();
    doc["fields"]["points_awarded"]["integerValue"] = 10;

    JsonObject gps = doc["fields"]["gps_drop"].createNestedObject("mapValue").createNestedObject("fields");
    gps["lat"]["doubleValue"] = 22.4725;
    gps["lon"]["doubleValue"] = 91.9845;

    String requestBody;
    serializeJson(doc, requestBody);
    int httpCode = http.POST(requestBody);

    Serial.print("Firestore response: ");
    Serial.println(httpCode);
    http.end();
  }
}

void rejectPrivilege() {
  displayMessage("Privilege failed\nTry again");
  digitalWrite(RED_LED, HIGH); vTaskDelay(pdMS_TO_TICKS(3000)); digitalWrite(RED_LED, LOW);
}

void resetSystem() {
  displayMessage("Ride completed\nReady for next user");
  vTaskDelay(pdMS_TO_TICKS(3000));
  displayMessage("Stand on block\nto request ride");
}

void displayMessage(String msg) {
  display.clearDisplay();
  display.setTextSize(1.4);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println(msg);
  display.display();
}
