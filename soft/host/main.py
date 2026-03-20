import sys
import struct
import termios
import tty
import time
import serial
import threading

# ===== コマンド定義 =====
CMD_SERVO     = 0x01
CMD_STEP_MOVE = 0x02
CMD_STEP_RUN  = 0x03
CMD_STEP_STOP = 0x04

# ===== エラーコード =====
ERR_UNKNOWN_CMD = 0xE0
ERR_INVALID_IDX = 0xE1
ERR_INVALID_VAL = 0xE2
ERR_NAMES = {
    ERR_UNKNOWN_CMD: "不明なコマンド",
    ERR_INVALID_IDX: "無効なインデックス",
    ERR_INVALID_VAL: "無効な値",
}

DEFAULT_SPEED = 700
SLEEP_SEC = 4

class MotorController:

    def __init__(self, port: str, baudrate: int = 115200):
        self.ser = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)  # Arduino リセット待ち

        self._stop_event = threading.Event()
        self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._recv_thread.start()

    # -------------------------
    # シリアル送信（4バイト固定）
    # -------------------------

    def _send(self, cmd: int, index: int, value: int):
        value_clamped = max(-32768, min(32767, int(value)))
        packet = struct.pack('>BBh', cmd, index, value_clamped)
        self.ser.write(packet)

    # -------------------------
    # エラー受信ループ（別スレッド）
    # -------------------------

    def _recv_loop(self):
        while not self._stop_event.is_set():
            if self.ser.in_waiting > 0:
                b = self.ser.read(1)[0]
                name = ERR_NAMES.get(b, f"不明(0x{b:02X})")
                print(f"\n[Arduino ERROR] {name} (0x{b:02X})")
            time.sleep(0.01)

    # -------------------------
    # インデックス検証
    # -------------------------

    def _check_servo(self, index):
        if not (1 <= index <= 8):
            raise ValueError("サーボインデックスは 1〜8")

    def _check_stepper(self, index):
        if not (1 <= index <= 4):
            raise ValueError("ステッパーインデックスは 1〜4")

    # -------------------------
    # Servo
    # -------------------------

    def set_servo_angle(self, index: int, angle: int):
        """サーボ角度指定 (0〜180)"""
        self._check_servo(index)
        self._send(CMD_SERVO, index, angle)

    # -------------------------
    # Stepper 相対移動
    # -------------------------

    def step_move(self, index: int, steps: int):
        """相対ステップ移動（正=前進、負=後退）"""
        self._check_stepper(index)
        self._send(CMD_STEP_MOVE, index, steps)

    def step_forward(self, index: int, steps: int):
        self.step_move(index, abs(steps))

    def step_backward(self, index: int, steps: int):
        self.step_move(index, -abs(steps))

    # -------------------------
    # Stepper 連続回転
    # -------------------------

    def auto_forward(self, index: int, speed: int = DEFAULT_SPEED):
        """連続前進（速度指定）"""
        self._check_stepper(index)
        self._send(CMD_STEP_RUN, index, abs(speed))

    def auto_backward(self, index: int, speed: int = DEFAULT_SPEED):
        """連続後退（速度指定）"""
        self._check_stepper(index)
        self._send(CMD_STEP_RUN, index, -abs(speed))

    # -------------------------
    # Stepper 停止
    # -------------------------

    def stop(self, index: int):
        """ステッパー停止"""
        self._check_stepper(index)
        self._send(CMD_STEP_STOP, index, 0)

    # -------------------------
    # 終了処理
    # -------------------------

    def close(self):
        self._stop_event.set()
        self.ser.close()


# ===== キー入力 =====

def get_key() -> str:
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return ch


# ===== メインループ =====

def forward_LF(mc: MotorController):
    mc.auto_forward(3)

def backward_LF(mc: MotorController):
    mc.auto_backward(3)

def stop_LF(mc: MotorController):
    mc.stop(3)

def forward_RF(mc: MotorController):
    mc.auto_backward(4)

def backward_RF(mc: MotorController):
    mc.auto_forward(4)

def stop_RF(mc: MotorController):
    mc.stop(4)

def forward_LB(mc: MotorController):
    mc.auto_forward(2)

def backward_LB(mc: MotorController):
    mc.auto_backward(2)

def stop_LB(mc: MotorController):
    mc.stop(2)

def forward_RB(mc: MotorController):
    mc.auto_backward(1)

def backward_RB(mc: MotorController):
    mc.auto_forward(1)

def stop_RB(mc: MotorController):
    mc.stop(1)

def control_loop(mc: MotorController):
    print("w : 前進")
    print("s : 後退")
    print("a : 左移動")
    print("d : 右移動")
    print("u : 左前")
    print("h : 左後")
    print("j : 右前")
    print("k : 右後")
    print("l : 左旋回")
    print("r : 右旋回")
    print("p : 停止")
    print("q : 終了")

    while True:
        key = get_key()

        if key == 'w':
            forward_LF(mc)
            forward_RF(mc)
            forward_LB(mc)
            forward_RB(mc)
        elif key == 's':
            backward_LF(mc)
            backward_RF(mc)
            backward_LB(mc)
            backward_RB(mc)

        elif key == 'a':
            backward_LF(mc)
            forward_RF(mc)
            forward_LB(mc)
            backward_RB(mc)
        elif key == 'd':
            forward_LF(mc)
            backward_RF(mc)
            backward_LB(mc)
            forward_RB(mc)

        elif key == 'l':
            backward_LF(mc)
            forward_RF(mc)
            backward_LB(mc)
            forward_RB(mc)
        elif key == 'r':
            forward_LF(mc)
            backward_RF(mc)
            forward_LB(mc)
            backward_RB(mc)

        elif key == 'u':
            stop_LF(mc)
            forward_RF(mc)
            forward_LB(mc)
            stop_RB(mc)
        elif key == 'h':
            backward_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            backward_RB(mc)
        elif key == 'j':
            forward_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            forward_RB(mc)
        elif key == 'k':
            stop_LF(mc)
            backward_RF(mc)
            backward_LB(mc)
            stop_RB(mc)

        elif key == 'c':
            forward_LF(mc)
            forward_RF(mc)
            forward_LB(mc)
            forward_RB(mc)
            time.sleep(SLEEP_SEC)
            backward_LF(mc)
            backward_RF(mc)
            backward_LB(mc)
            backward_RB(mc)
            time.sleep(SLEEP_SEC)
            stop_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            stop_RB(mc)
            time.sleep(SLEEP_SEC)

            backward_LF(mc)
            forward_RF(mc)
            forward_LB(mc)
            backward_RB(mc)
            time.sleep(SLEEP_SEC)
            forward_LF(mc)
            backward_RF(mc)
            backward_LB(mc)
            forward_RB(mc)
            time.sleep(SLEEP_SEC)
            stop_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            stop_RB(mc)
            time.sleep(SLEEP_SEC)

            backward_LF(mc)
            forward_RF(mc)
            backward_LB(mc)
            forward_RB(mc)
            time.sleep(SLEEP_SEC)
            forward_LF(mc)
            backward_RF(mc)
            forward_LB(mc)
            backward_RB(mc)
            time.sleep(SLEEP_SEC)
            stop_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            stop_RB(mc)
            time.sleep(SLEEP_SEC)

            stop_LF(mc)
            forward_RF(mc)
            forward_LB(mc)
            stop_RB(mc)
            time.sleep(SLEEP_SEC)
            stop_LF(mc)
            backward_RF(mc)
            backward_LB(mc)
            stop_RB(mc)
            time.sleep(SLEEP_SEC)
            backward_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            backward_RB(mc)
            time.sleep(SLEEP_SEC)
            forward_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            forward_RB(mc)
            time.sleep(SLEEP_SEC)
            stop_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            stop_RB(mc)

        elif key == 'p':
            stop_LF(mc)
            stop_RF(mc)
            stop_LB(mc)
            stop_RB(mc)
        elif key == 'q':
            mc.stop(1)
            mc.stop(2)
            mc.stop(3)
            mc.stop(4)
            break


# ===== 起動 =====

if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("使い方: python motor_controller.py <ポート>")
        print("例:     python motor_controller.py /dev/ttyUSB0")
        print("例:     python motor_controller.py COM3")
        sys.exit(1)

    PORT = sys.argv[1]

    mc = MotorController(PORT)
    try:
        control_loop(mc)
    except KeyboardInterrupt:
        print("中断")
    finally:
        mc.close()
