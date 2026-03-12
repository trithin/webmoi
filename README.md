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

## 5) Xem web (nếu bạn chạy trên server/VM)

Nếu chạy local máy bạn:
- Mở trình duyệt vào `http://localhost:8000`.

Nếu chạy trong server/VM/container:
- Chạy app với `--host 0.0.0.0` (đã có ở lệnh trên).
- Mở firewall/security group cho port `8000`.
- Truy cập theo IP server: `http://<SERVER_IP>:8000`.

Nếu không vào được, kiểm tra nhanh:

```bash
ss -ltnp | rg 8000
curl -I http://127.0.0.1:8000
```

## 6) Đẩy code lên GitHub

### Tạo repo mới trên GitHub rồi push

```bash
git remote add origin https://github.com/<your-user>/<repo-name>.git
git push -u origin work
```

> Nhánh hiện tại đang là `work`, bạn có thể giữ nguyên hoặc đổi tên thành `main`:

```bash
git branch -M main
git push -u origin main
```

### Nếu remote `origin` đã tồn tại

```bash
git remote -v
git push
```
