## Webmoi Piper TTS

Website FastAPI cho phép:
- Đăng ký / đăng nhập tài khoản.
- Nhập text và tạo audio bằng Piper.
- Chỉnh các tham số `length_scale` (tốc độ), `noise_scale`, `noise_w`.

## 1) Chuẩn bị voice model

Copy model của bạn vào thư mục `voices/`, ví dụ:

- `voices/vi_female.onnx`
- `voices/vi_female.onnx.json` *(hoặc `voices/vi_female.json`)*

Bạn có thể để nhiều cặp model/config trong thư mục này, hệ thống sẽ tự quét.

## 2) Cài đặt

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Cài Piper và đảm bảo lệnh `piper` chạy được trong shell.

Nếu binary không phải tên `piper`, set biến:

```bash
export PIPER_BIN=/path/to/piper
```

## 3) Chạy ứng dụng

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Mở: `http://localhost:8000`

## 4) Cấu hình thêm

- `SECRET_KEY`: khóa ký cookie session.
- `VOICES_DIR`: thư mục chứa `.onnx` và `.json`.
- `OUTPUT_DIR`: thư mục file `.wav` tạo ra.

Ví dụ:

```bash
export SECRET_KEY="your-random-secret"
export VOICES_DIR="/data/piper_voices"
export OUTPUT_DIR="/data/generated"
```
