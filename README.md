# Threads Video VN

Skill Codex và công cụ dòng lệnh để dựng video 9:16 từ bài Threads công khai cùng phản hồi trong chính luồng đó. Đầu ra gồm MP4 1080 × 1920 có tiếng Việt và một tệp `.sources.json` để đối chiếu. Toàn bộ phần kể chuyện lấy từ văn bản trên Threads. Chương trình không nhận kịch bản viết tay.

## Bắt đầu

Dùng Python 3.12, FFmpeg có `ffprobe`, Chrome hoặc Chromium. Cần Node.js và npm nếu tự dựng nền 3D. Mở PowerShell tại thư mục chứa tệp này.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m playwright install chromium
& $py -m unittest discover -s tests -v
& $py scripts/threads.py top --query "đi làm" --query "đặt tên" --days 7
```

Có thể bỏ bước tải Chromium khi đã có Chrome. Lần đầu tạo giọng, VieNeu tải mô hình vào bộ nhớ đệm. Bài viết, giọng nói, ảnh đại diện và video đều được xử lý trên máy. Cần mạng để đọc Threads và lấy các tài nguyên chưa có.

Để dùng với Codex, đặt thư mục `threads-video-vn` chứa `SKILL.md` trong thư mục skills cá nhân của Codex. Sau khi nạp lại danh sách skill, gọi `$threads-video-vn` kèm URL hoặc một chủ đề. Ví dụ có thể yêu cầu “Tìm một bài đang được bàn nhiều tuần này về đi làm, đọc các nhánh rồi dựng clip với ba bình luận thật”.

## Chọn bài và đọc bình luận

1. `top` mở trang Top công khai cho từng từ khóa, mặc định xét 7 ngày gần nhất. Xem kết quả trong `.threads-video/top.json`. Điểm ưu tiên bài mới có nhiều phản hồi, lượt thích, đăng lại và chia sẻ hiển thị. Đây là cách chọn trong kết quả đọc được, phạm vi giới hạn theo từ khóa và thời điểm.
2. Chọn một URL từ kết quả hoặc dùng liên kết do người xem cung cấp. `read` hiển thị bài gốc và từng phản hồi đọc được, lưu vào `.threads-video/ID_BÀI.json`. Xem trường `group` và giữ nguyên thứ tự đối đáp. Tránh các bài phụ thuộc hình ảnh và các chuỗi thiếu ngữ cảnh.
3. Thay các biến sau bằng liên kết đã đọc. Có thể lặp `--reply` theo số bình luận cần dùng. Nếu đã nêu `--count`, số liên kết phải khớp.

```powershell
$post = Read-Host "Dán liên kết bài Threads"
& $py scripts/threads.py read $post
$r1 = Read-Host "Liên kết phản hồi đầu tiên"
$r2 = Read-Host "Liên kết phản hồi tiếp theo"
$r3 = Read-Host "Liên kết phản hồi thứ ba"
& $py scripts/threads.py make --url $post --reply $r1 --reply $r2 --reply $r3 --count 3 --tone warm --output clip.mp4
& $py scripts/threads.py verify clip.mp4
```

`make` luôn mở lại bài gốc. Nếu đã chạy `read` cùng thư mục làm việc, các mục được chọn còn được so với bản đã đọc. Khi nội dung thay đổi, đọc lại và xem xét trước khi dựng. Liên kết lạ, phản hồi trùng, thiếu đầu nhánh, phản hồi bị xóa hoặc thiếu số lượng đều làm lệnh dừng. Nếu Threads đòi đăng nhập, giới hạn truy cập hoặc đổi giao diện, có thể không đọc được bài. Công cụ chỉ dùng giao diện công khai trong trình duyệt mới, không dùng cookie tài khoản và không mở khóa phần ẩn.

Để tự chọn, bỏ `--reply`. Lệnh `make --query "đi làm" --count 3 --days 7 --tone warm` thử tối đa 5 bài mới trong danh sách đã xếp hạng, dừng khi tìm được đủ phản hồi phù hợp. Có thể lặp `--query`. Khi chỉ định `--url`, chương trình chỉ dùng bài đó. Nên đọc kỹ từng nhánh trước khi chia sẻ clip.

## Nền, giọng và âm thanh

Dùng chung thư mục `--work` cho cả loạt, đặt tùy chọn này **trước** tên lệnh. Mặc định là `.threads-video`. Để dùng nền riêng, đặt ba MP4 dọc tên `sky.mp4`, `room.mp4` và `eat.mp4` trong `.threads-video/media`. Hoặc chuẩn bị bằng các lệnh sau, chỉ chạy cho những nền cần tạo.

```powershell
npm install --ignore-scripts --prefix .threads-video/media three@0.180.0
& $py scripts/threads.py assets sky
& $py scripts/threads.py assets room
& $py scripts/threads.py assets eat
& $py scripts/threads.py next
```

- Mỗi clip dùng một loại nền. Thứ tự là parkour → bếp nhỏ → ăn uống. Lịch được cập nhật sau khi kiểm tra tệp thành công. Dựng lại cùng mã bài giữ loại nền ban đầu. Chạy lần lượt các clip để giữ đúng thứ tự. Có thể đổi biến thể parkour bằng cách tạo `assets spring` và dùng `spring.mp4` làm `sky.mp4`.
- `--tone warm` dùng nhạc dịu cho lời chia sẻ. `--tone fun` dùng nhạc vui. Mỗi tài khoản có một giọng tổng hợp nhất quán. Có thể chỉ định `--voice "username=Trúc Ly"` với tên tài khoản và giọng có sẵn trong VieNeu. Hệ thống giữ nguyên chữ trên thẻ, ước lượng thời điểm tô vàng theo từng cụm, bỏ một số ký hiệu cười khi phát âm và đọc dấu cộng thành “cộng”.
- Với chuyện vui, chạy `assets memes` rồi thêm `--meme "ID_PHẢN_HỒI:what-the-hell"` vào lệnh `make --url`. Có thể chọn `jjj-laughing`, `what-meme`, `vn-a-du-duoc-day` hoặc `laugh-cuoi`. Mỗi đoạn phản ứng dùng cả hình và tiếng gốc, tách khỏi lời đọc.
- `--replace` cho phép thay thế cặp tệp đầu ra. `verify` kiểm tra SHA-256 của video, thứ tự thẻ, tác giả và văn bản ghép lại trong tệp nguồn. Muốn kiểm tra tình trạng hiện tại trên Threads, mở các liên kết trong `rows` hoặc chạy lại `read`. Các mốc thời gian lưu theo UTC, ngày trên thẻ theo giờ Việt Nam.

## Cấu hình và nguồn tài nguyên

Trên Windows có thể chạy `.\scripts\run.ps1 next` và các lệnh khác. Nếu dùng một thư mục chạy riêng, đặt `TVV_HOME` hoặc ghi đường dẫn vào `local-runtime.txt` ở thư mục skill. Thư mục chạy riêng chứa `.venv`, `models` và `media`. Nếu chưa cấu hình, lệnh dùng Python đang hoạt động. Các biến tùy chọn khác gồm `TVV_WORK`, `TVV_LIBRARY`, `TVV_THREE_DIR`, `TVV_VOICE_PYTHON` và `TVV_CPU=1` để mã hóa video bằng CPU.

Gói mã giữ các cảnh Three.js và bộ tạo nhạc. Giọng đọc dùng [VieNeu-TTS](https://pypi.org/project/vieneu/). Tùy chọn tải nền ăn uống dùng cảnh [mì](https://mixkit.co/free-stock-video/young-woman-enjoying-noodles-on-her-lunch-break-48898/) và [sushi](https://mixkit.co/free-stock-video/japanese-sushi-rolls-with-chopsticks-48658/) của Mixkit. Các tệp phản ứng lấy từ [thread-to-video](https://github.com/Gressi-177/thread-to-video/tree/15480f007fa37aa112a4573fb1a4c4c948b65fe6/assets/memes). Biểu tượng Threads dùng để nhận diện nguồn bài.

Giữ dữ liệu chạy và `.sources.json` ngoài kho mã. Tệp nguồn có tên tài khoản, nguyên văn và liên kết. Kiểm tra quyền sử dụng bài, hình ảnh, giọng và đoạn phản ứng trước khi phát hành. Skill không tự đăng bài.
