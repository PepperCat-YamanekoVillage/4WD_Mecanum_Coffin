#include <Arduino.h>
#include <Servo.h>
#include <AccelStepper.h>

// ===== Servo =====
const int servoPins[8] = {22, 26, 27, 28, 15, 14, 16, 17};
Servo servos[8];

// ===== Stepper =====
#define STEPS_PER_REV 4096

AccelStepper stepper1(AccelStepper::HALF4WIRE, 21, 19, 20, 18);
AccelStepper stepper2(AccelStepper::HALF4WIRE, 10, 12, 11, 13);
AccelStepper stepper3(AccelStepper::HALF4WIRE,  9,  7,  8,  6);
AccelStepper stepper4(AccelStepper::HALF4WIRE,  5,  3,  4,  2);

AccelStepper* steppers[4] = {
  &stepper1, &stepper2, &stepper3, &stepper4
};

// 連続回転モード管理
bool continuousMode[4] = {false, false, false, false};

// ===== プロトコル定数 =====
#define CMD_SERVO    0x01
#define CMD_STEP_REL 0x02
#define CMD_STEP_SPD 0x03
#define CMD_STOP     0x04

#define ERR_UNKNOWN_CMD  0xE0
#define ERR_INVALID_IDX  0xE1
#define ERR_INVALID_VAL  0xE2

// ===== セットアップ =====
void setup() {
  Serial.begin(115200);

  for (int i = 0; i < 8; i++) {
    servos[i].attach(servoPins[i]);
    servos[i].write(90);
  }

  for (int i = 0; i < 4; i++) {
    steppers[i]->setMaxSpeed(800);
    steppers[i]->setAcceleration(400);
  }
}

// ===== エラー送信 =====
void sendError(uint8_t code) {
  Serial.write(code);
}

// ===== コマンド処理 =====
void processCommand(uint8_t cmd, uint8_t index, int16_t value) {

  switch (cmd) {

    case CMD_SERVO: {
      if (index < 1 || index > 8) { sendError(ERR_INVALID_IDX); return; }
      if (value < 0 || value > 180) { sendError(ERR_INVALID_VAL); return; }
      servos[index - 1].write((int)value);
      break;
    }

    case CMD_STEP_REL: {
      if (index < 1 || index > 4) { sendError(ERR_INVALID_IDX); return; }
      int i = index - 1;
      continuousMode[i] = false;
      steppers[i]->setMaxSpeed(800);
      steppers[i]->setAcceleration(400);
      steppers[i]->move(value);
      break;
    }

    case CMD_STEP_SPD: {
      if (index < 1 || index > 4) { sendError(ERR_INVALID_IDX); return; }
      int i = index - 1;
      continuousMode[i] = true;
      steppers[i]->setMaxSpeed(abs(value) + 1);
      steppers[i]->setSpeed(value);
      break;
    }

    case CMD_STOP: {
      if (index < 1 || index > 4) { sendError(ERR_INVALID_IDX); return; }
      int i = index - 1;
      continuousMode[i] = false;
      steppers[i]->stop();
      steppers[i]->setCurrentPosition(steppers[i]->currentPosition());
      break;
    }

    default:
      sendError(ERR_UNKNOWN_CMD);
      break;
  }
}

// ===== メインループ =====
void loop() {

  // シリアル受信（4バイト固定）
  if (Serial.available() >= 4) {
    uint8_t cmd     = Serial.read();
    uint8_t index   = Serial.read();
    uint8_t val_h   = Serial.read();
    uint8_t val_l   = Serial.read();
    int16_t value   = (int16_t)((val_h << 8) | val_l);
    processCommand(cmd, index, value);
  }

  // ステッパー駆動
  for (int i = 0; i < 4; i++) {
    if (continuousMode[i]) {
      steppers[i]->runSpeed();
    } else {
      steppers[i]->run();
    }
  }
}
