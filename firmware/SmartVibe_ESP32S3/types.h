// รูปร่างของข้อมูลที่ทุกไฟล์ใช้ร่วมกัน
#pragma once
#include <Arduino.h>
#include "config.h"

// ข้อมูลหนึ่งจังหวะเวลา อ่านครบทั้ง 3 ชั้น
struct Sample_t {
  uint64_t epoch_ms;              // ใช้เป็นคีย์ใน Firebase ปัดให้ลงตัว 20 ms แล้ว
  float ax[N_FLOORS];
  float ay[N_FLOORS];
  float az[N_FLOORS];
};

// ข้อมูลหนึ่งชุดที่ส่งขึ้นคลาวด์พร้อมกัน
struct Batch_t {
  Sample_t s[BATCH_SIZE];
  uint16_t n;
};

// ตัวนับไว้ดูสุขภาพระบบ ส่งไปพร้อมชีพจร
struct Stats_t {
  volatile uint32_t sent;      // ส่งสำเร็จกี่ sample
  volatile uint32_t failed;    // ส่งไม่สำเร็จ
  volatile uint32_t dropped;   // ทิ้งเพราะคิวเต็ม
};
