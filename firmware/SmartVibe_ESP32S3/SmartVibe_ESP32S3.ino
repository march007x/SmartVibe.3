// SmartVibe — ฝั่งบอร์ด
// บอร์ด ESP32-S3 + เซ็นเซอร์วัดความสั่น 3 ตัว (ชั้นละตัว)
//
// ไฟล์นี้แค่ประกอบร่าง งานจริงอยู่ในไฟล์อื่น
//   config.h    ค่าคงที่ทั้งหมด แก้ที่นี่
//   secrets.h   รหัส WiFi และ Firebase — ต้องสร้างเอง ดู secrets.h.example
//   types.h     รูปร่างของข้อมูล
//   timebase.*  เรื่องเวลาและการตั้งชื่อคีย์
//   sensors.*   อ่านค่าจากเซ็นเซอร์
//   uploader.*  คุยกับ Firebase
//   tasks.*     แยกงานอ่านกับงานส่งไปคนละคอร์

#include "config.h"
#include "timebase.h"
#include "sensors.h"
#include "uploader.h"
#include "tasks.h"

void setup() {
  Serial.begin(115200);
  delay(2000);                 // รอพอร์ต USB พร้อมก่อน ไม่งั้นข้อความแรก ๆ หาย
  Serial.println("\n===== SmartVibe =====");

  if (!sensorsBegin()) { Serial.println("❌ เซ็นเซอร์ล้มเหลว"); ESP.restart(); }
  sensorsScan();               // สแกนดูว่าเซ็นเซอร์ครบไหม ไว้ไล่หาสายหลุด

  if (!uploaderBegin()) { Serial.println("❌ เครือข่ายล้มเหลว"); ESP.restart(); }

  Serial.print("sync NTP");
  if (!timebaseBegin()) {
    // ไม่มีเวลาที่ถูกต้อง = ตั้งชื่อคีย์ผิด แล้วหน้าเว็บจะค้าง ยอม restart ดีกว่า
    Serial.println("\n❌ NTP ล้มเหลว → restart");
    delay(2000);
    ESP.restart();
  }
  Serial.printf("\n✅ NTP ok — epoch_ms = %s\n", keyOf(epochMillis()).c_str());

  if (!tasksBegin()) ESP.restart();
  Serial.println("✅ SmartVibe พร้อมทำงาน\n");
}

void loop() {
  vTaskDelay(pdMS_TO_TICKS(1000));   // ว่าง ๆ เพราะงานจริงแยกไปอยู่คนละคอร์หมดแล้ว
}
