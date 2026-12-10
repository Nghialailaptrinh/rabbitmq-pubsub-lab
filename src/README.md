# Thực hành Publisher–Subscriber Pattern với RabbitMQ

**Sinh viên:** Nguyễn Trung Nghĩa  
**Mã sinh viên:** 24020251

## 1. Mục tiêu

- Tìm hiểu và triển khai Publisher–Subscriber Pattern bằng RabbitMQ.
- Phân biệt Publisher–Subscriber và Competing Consumers.
- Kiểm chứng khả năng lưu giữ thông báo khi Subscriber ngừng hoạt động.
- Kiểm chứng khả năng mở rộng và xử lý thông báo trùng lặp.

## 2. Kiến trúc hệ thống

Hệ thống sử dụng RabbitMQ với Fanout Exchange để phân phối thông báo đăng ký môn học đến các Subscriber.

| Chương trình | Vai trò | Chức năng |
|---|---|---|
| Đăng ký | Publisher | Phát thông báo đăng ký môn học và gửi lại thông báo cũ |
| Email | Subscriber | In thông báo đã gửi email xác nhận |
| Học phí | Subscriber | Tính tổng học phí theo số tín chỉ |
| Thời khóa biểu | Subscriber | Cập nhật danh sách môn học |
| Thống kê | Subscriber bổ sung | Thống kê số sinh viên đăng ký từng môn |

Công nghệ sử dụng: Python, Pika, RabbitMQ, Docker Compose và SQLite.

Đơn giá học phí: 500.000 đồng/tín chỉ.

## 3. Hướng dẫn khởi động

```powershell
$env:LAB_CASE = "normal"
$env:TUITION_TEMPORARY = "0"
$env:TUITION_UNSAFE = "0"

docker compose up -d --build
docker compose ps
```

Kiểm tra các Subscriber đã sẵn sàng:

```powershell
docker compose logs --tail=20 email tuition schedule
```

RabbitMQ Management UI: http://localhost:15672

- Username: `lab`
- Password: `labpass`

## 4. Trả lời câu hỏi và kết quả thực nghiệm

### Câu 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Trả lời:** Có. RabbitMQ sử dụng Fanout Exchange để phân phối một thông báo đến tất cả các Queue đã Binding với Exchange. Do mỗi Subscriber có một Queue riêng nên cả ba chương trình đều nhận được cùng một thông báo và xử lý độc lập.

**Kết quả thực nghiệm:** Sinh viên SV001 đăng ký môn INT1001 có 3 tín chỉ. Email in thông báo xác nhận, Học phí cộng 1.500.000 đồng và Thời khóa biểu thêm môn INT1001. Cả ba chương trình đều nhận cùng một Event ID và gửi ACK sau khi xử lý.

![Minh chứng câu 1](screenshots/01-publish-subscribe.png)

### Câu 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

**Trả lời:** Ba chương trình trở thành các Competing Consumers. RabbitMQ phân phối mỗi thông báo cho một Consumer xử lý thay vì sao chép thông báo cho tất cả Consumer. Vì vậy, các chương trình không nhận được đầy đủ thông báo để thực hiện nhiệm vụ riêng. Muốn triển khai đúng Publisher–Subscriber Pattern, mỗi Subscriber cần có một Queue riêng.

**Kết quả thực nghiệm:** Hàng đợi `shared.queue` có 3 Consumer. Khi sinh viên SV002 đăng ký môn INT2001, chỉ chương trình Email nhận và xử lý thông báo này.

![Minh chứng câu 2](screenshots/02-shared-queue.png)

### Câu 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

**Trả lời:** Điều này phụ thuộc vào cấu hình Queue. Nếu sử dụng Queue tạm thời, Queue sẽ bị xóa khi Học phí ngắt kết nối. Những thông báo được gửi trong khoảng thời gian đó không được lưu cho Học phí. Để khắc phục, sử dụng Durable Queue có tên cố định, không tự động xóa và được Binding trước khi phát thông báo. Kết hợp Persistent Message và Manual ACK giúp tăng độ tin cậy của quá trình truyền nhận.

#### Thí nghiệm 3A: Sử dụng Queue tạm thời

Cấu hình:

```python
durable=False
exclusive=True
auto_delete=True
```

Khi tắt Học phí, Queue tạm thời bị xóa. Sau khi khởi động lại, chương trình tạo một Queue mới và không nhận lại các thông báo đã được gửi trước khi Queue mới được Binding.

Ảnh minh chứng cho thấy Queue cũ và Queue mới có tên khác nhau, đồng thời log Học phí không xuất hiện thông báo đăng ký được xử lý. Cơ chế mất thông báo được xác định từ kết quả quan sát kết hợp với cấu hình Queue trong mã nguồn.

![Queue tạm thời](screenshots/03a-offline-message-lost.webp)

#### Thí nghiệm 3B: Sử dụng Durable Queue

Cấu hình:

```python
durable=True
auto_delete=False
```

Publisher gửi Persistent Message:

```python
delivery_mode=2
```

Sau khi tắt Học phí và đăng ký 5 môn cho sinh viên SV004, RabbitMQ ghi nhận:

| Queue | Durable | Messages ready | Consumers |
|---|---|---:|---:|
| offline.tuition.queue | true | 5 | 0 |

![Năm thông báo đang chờ xử lý](screenshots/03b-durable-queue-waiting.png)

Khi bật lại Học phí, chương trình nhận và xử lý đầy đủ 5 thông báo.

| Môn học | Học phí cộng thêm | Tổng học phí |
|---|---:|---:|
| SAFE1 | 1.500.000đ | 1.500.000đ |
| SAFE2 | 1.500.000đ | 3.000.000đ |
| SAFE3 | 1.500.000đ | 4.500.000đ |
| SAFE4 | 1.500.000đ | 6.000.000đ |
| SAFE5 | 1.500.000đ | 7.500.000đ |

![Học phí nhận đủ năm thông báo](screenshots/03c-durable-queue-recovered.png)

**Kết luận:** Học phí nhận đủ 5/5 thông báo sau khi hoạt động trở lại, tổng học phí chính xác là 7.500.000 đồng.

### Câu 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Trả lời:** Không. Publisher chỉ gửi thông báo vào Exchange mà không cần biết những Subscriber nào đang tồn tại. Chương trình Thống kê chỉ cần tạo Queue riêng và Binding với Exchange hiện có. Đây là đặc điểm liên kết lỏng (Loose Coupling) của Publisher–Subscriber Pattern, giúp hệ thống dễ dàng mở rộng mà không cần sửa đổi Publisher.

**Kết quả thực nghiệm:** Bổ sung chương trình Thống kê mà không thay đổi mã nguồn `registration.py`. Khi hai sinh viên SV005 và SV006 đăng ký môn INT4001, chương trình Thống kê ghi nhận sĩ số tăng từ 1 lên 2. RabbitMQ đồng thời ghi nhận 4 Queue riêng có Consumer hoạt động.

![Bổ sung Subscriber Thống kê](screenshots/04-new-subscriber.webp)

### Câu 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

**Trả lời:** Có, nếu chương trình Học phí không kiểm tra thông báo trùng lặp. Để khắc phục, sử dụng Idempotent Consumer: mỗi thông báo có một Event ID duy nhất, chương trình lưu các Event ID đã xử lý vào cơ sở dữ liệu và bỏ qua những thông báo có Event ID trùng. Việc lưu Event ID và cập nhật học phí được thực hiện trong cùng một transaction để đảm bảo tính nhất quán.

#### Thí nghiệm 5A: Chưa chống xử lý trùng

Sinh viên SV007 đăng ký môn INT5001 có 3 tín chỉ. Cùng một thông báo được gửi hai lần với cùng Event ID.

| Lần nhận | Học phí cộng thêm | Tổng học phí |
|---|---:|---:|
| Lần 1 | 1.500.000đ | 1.500.000đ |
| Lần 2 | 1.500.000đ | 3.000.000đ |

Kết quả: Học phí bị cộng hai lần, gây sai lệch dữ liệu.

![Lỗi cộng học phí trùng](screenshots/05a-duplicate-bug.png)

#### Thí nghiệm 5B: Áp dụng Idempotent Consumer

Sinh viên SV008 đăng ký môn INT5001 có 3 tín chỉ. Chương trình nhận lại thông báo có cùng Event ID nhưng phát hiện thông báo đã được xử lý và bỏ qua việc cộng tiền lần thứ hai.

| Lần nhận | Học phí cộng thêm | Tổng học phí |
|---|---:|---:|
| Lần 1 | 1.500.000đ | 1.500.000đ |
| Lần 2 | 0đ | 1.500.000đ |

Log chương trình xuất hiện trạng thái `DUPLICATE` và gửi ACK cho thông báo trùng.

![Khắc phục lỗi bằng Idempotent Consumer](screenshots/05b-idempotent-consumer.webp)

**Kết luận:** Sau khi áp dụng Idempotent Consumer, việc nhận lại cùng một thông báo không làm thay đổi tổng học phí.

## 5. Tổng hợp kết quả

| Câu | Nội dung kiểm chứng | Kết quả |
|---|---|---|
| 1 | Publisher–Subscriber | Cả 3 Subscriber nhận thông báo |
| 2 | Competing Consumers | Một Consumer xử lý mỗi thông báo trong lần giao thành công |
| 3 | Durable Queue | Nhận lại đủ 5 thông báo sau khi bật Học phí |
| 4 | Loose Coupling | Thêm Subscriber không cần sửa Publisher |
| 5 | Idempotent Consumer | Không cộng học phí trùng lặp |

## 6. Kết luận

Publisher–Subscriber Pattern giúp các thành phần giao tiếp bất đồng bộ, giảm sự phụ thuộc trực tiếp và tăng khả năng mở rộng của hệ thống.

RabbitMQ hỗ trợ triển khai mẫu kiến trúc này thông qua Fanout Exchange, Binding và Queue riêng cho từng Subscriber. Tuy nhiên, để đảm bảo độ tin cậy và tính nhất quán của dữ liệu, cần kết hợp Durable Queue, Persistent Message, Manual ACK và Idempotent Consumer.

## 7. Dừng hệ thống

```powershell
docker compose down
```
