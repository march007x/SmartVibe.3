// ค่าคงที่ทั้งหมดของฝั่งบอร์ด อยากปรับอะไรมาที่นี่ที่เดียว
// ไฟล์นี้ไม่มีความลับ จึงอัปขึ้น GitHub ได้
#pragma once

// ---------- Firebase ----------
// DB_PATH ต้องตรงกับที่ตั้งไว้ใน smartvibe/config.py เป๊ะ ๆ
// ถ้าสองฝั่งชี้คนละที่ ข้อมูลจะไม่มาถึงหน้าเว็บเลย
#define DB_PATH    "/History3F"
#define META_PATH  "/History3F_meta"

// ---------- ขา I2C (ESP32-S3) ----------
#define I2C_SDA      8
#define I2C_SCL      9
#define TCA_ADDR     0x70
#define I2C_FREQ     400000

// เซ็นเซอร์แต่ละชั้นเสียบอยู่ช่องไหนของตัวสลับสัญญาณ
#define CH_FLOOR1    0
#define CH_FLOOR2    1
#define CH_FLOOR3    2
#define N_FLOORS     3

// ---------- อัตราการสุ่มตัวอย่าง ----------
#define SAMPLE_HZ    50
#define KEY_STEP_MS  (1000 / SAMPLE_HZ)   // 20 ms ใช้เป็นระยะห่างของคีย์ด้วย

// ---------- การส่งข้อมูล ----------
#define BATCH_SIZE   25    // สะสมครบ 25 จุด (ครึ่งวินาที) ค่อยส่งทีเดียว
#define QUEUE_DEPTH  8     // พักไว้ได้ 8 ชุด เผื่อเน็ตหน่วงชั่วคราว

// ส่งครบ 3 แกน หรือส่งเฉพาะแกน X?
// หน้าเว็บใช้แค่แกน X อีกสองแกนส่งไปก็ทิ้งเปล่า ๆ แถมกินโควตาเป็น 3 เท่า
//   false = ส่งเฉพาะแกน X (แนะนำ ประหยัดราว 65%)
//   true  = ส่งครบ เผื่ออนาคตอยากเอา Y/Z ไปวิเคราะห์เพิ่ม
// เปลี่ยนค่านี้แล้วต้องแฟลชบอร์ดใหม่ ส่วนหน้าเว็บรองรับทั้งสองแบบอยู่แล้ว
#define SEND_ALL_AXES  false

// ---------- การลบข้อมูลเก่า ----------
#define ENABLE_AUTO_CLEANUP  true
#define KEEP_SECONDS         60UL     // เก็บข้อมูลย้อนหลังกี่วินาที ที่เก่ากว่านี้ลบทิ้ง
#define CLEANUP_EVERY_MS     15000UL
#define CLEANUP_CHUNK        200      // ลบครั้งละไม่เกินกี่คีย์ กันงานหนักเกินไปในรอบเดียว

// ---------- คาบงานประจำ ----------
#define HEARTBEAT_MS   5000UL
#define WATCHDOG_MS    10000UL
#define NVS_WRITE_MS   300000UL   // จดความจำถาวรทุก 5 นาทีพอ เขียนบ่อยไปหน่วยความจำจะพัง

// ---------- เกณฑ์ watchdog ----------
#define RSSI_MIN       -85
#define HEAP_MIN       30000

// ---------- NTP ----------
#define NTP_SERVER1    "pool.ntp.org"
#define NTP_SERVER2    "time.nist.gov"
#define GMT_OFFSET_SEC (7 * 3600)
#define DST_OFFSET_SEC 0
#define NTP_TIMEOUT_MS 20000
