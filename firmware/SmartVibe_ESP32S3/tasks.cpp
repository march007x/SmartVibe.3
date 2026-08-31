#include "tasks.h"
#include "config.h"
#include "types.h"
#include "sensors.h"
#include "timebase.h"
#include "uploader.h"

static QueueHandle_t batchQueue = nullptr;

// คอร์ 1 — คนอ่าน อ่านให้ตรงจังหวะ 50 ครั้งต่อวินาที
static void samplerTask(void *pv) {
  Batch_t buf;
  buf.n = 0;
  uint64_t prevKey = 0;
  TickType_t lastWake = xTaskGetTickCount();
  const TickType_t period = pdMS_TO_TICKS(KEY_STEP_MS);

  for (;;) {
    vTaskDelayUntil(&lastWake, period);   // นอนจนถึงจังหวะถัดไปพอดี ไม่ใช่นอนเท่า ๆ กัน

    Sample_t s;
    if (!sensorsRead(s)) continue;

    s.epoch_ms = quantize(epochMillis());
    // กันคีย์ชนกันเวลาสองรอบตกในช่วง 20 ms เดียวกันพอดี
    if (s.epoch_ms <= prevKey) s.epoch_ms = prevKey + KEY_STEP_MS;
    prevKey = s.epoch_ms;

    buf.s[buf.n++] = s;

    if (buf.n >= BATCH_SIZE) {
      // คิวเต็มก็ยอมทิ้ง ดีกว่ายืนรอแล้วทำให้จังหวะการอ่านเสีย
      if (xQueueSend(batchQueue, &buf, 0) != pdTRUE) g_stats.dropped += buf.n;
      buf.n = 0;
    }
  }
}

// คอร์ 0 — คนส่ง รับงานส่งข้อมูล ลบของเก่า และเช็คสุขภาพตัวเอง
static void uploaderTask(void *pv) {
  Batch_t buf;
  uint32_t lastCleanup = 0, lastHb = 0, lastWd = 0;

  for (;;) {
    if (xQueueReceive(batchQueue, &buf, pdMS_TO_TICKS(200)) == pdTRUE) {
      uploaderSendBatch(buf);
    }

    uint32_t now = millis();
    if (now - lastCleanup >= CLEANUP_EVERY_MS) { lastCleanup = now; uploaderCleanup();  }
    if (now - lastHb      >= HEARTBEAT_MS)     { lastHb      = now; uploaderHeartbeat();}
    if (now - lastWd      >= WATCHDOG_MS)      { lastWd      = now; uploaderWatchdog(); }
  }
}

bool tasksBegin() {
  batchQueue = xQueueCreate(QUEUE_DEPTH, sizeof(Batch_t));
  if (!batchQueue) { Serial.println("❌ สร้างคิวไม่สำเร็จ"); return false; }

  xTaskCreatePinnedToCore(samplerTask,  "sampler",   6144, NULL, 3, NULL, 1);
  xTaskCreatePinnedToCore(uploaderTask, "uploader", 12288, NULL, 2, NULL, 0);
  return true;
}
