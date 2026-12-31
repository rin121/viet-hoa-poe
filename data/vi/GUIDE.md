# Hướng dẫn dịch Path of Exile 2 sang tiếng Việt

## Nguyên tắc
- Dịch trọn nghĩa, tự nhiên, đúng ngữ cảnh game hành động nhập vai u tối. Không dịch từng chữ, không cắt cụt, không viết tắt tùy tiện.
- Viết gọn: tổng độ dài bản dịch của mỗi lô nên xấp xỉ bản gốc (tối đa khoảng 100% với DAT). Bỏ từ đệm thừa ("một cách", "những", "của bạn" khi đã rõ) nhưng giữ đủ ý.
- Dùng thống nhất thuật ngữ trong `glossary.json`.
- `increased` = "tăng", `reduced` = "giảm", `more` = "gia tăng", `less` = "suy giảm". Ví dụ: `{0}% increased Attack Speed` -> `Tăng {0}% tốc độ đánh`; `{0}% more Damage` -> `Gia tăng {0}% sát thương`; `{0:+d} to maximum Life` -> `{0:+d} Máu tối đa`; `Adds {0} to {1} Fire Damage` -> `Thêm {0} đến {1} sát thương Lửa`.
- Luôn giữ nguyên `Mana` và `Spirit`.
- Giữ tiếng Anh tên riêng: vật phẩm (kể cả currency, vật phẩm nhiệm vụ), skill, support, passive trọng yếu/then chốt, class, ascendancy, nhân vật, boss, địa danh, dân tộc. Ví dụ: "Tìm lối vào Red Vale trong Grelwood". Danh sách ở `keep_en.json`; mỗi lô có gợi ý `KEEP:`. Gợi ý chỉ để tham khảo: nếu từ đó đang dùng theo nghĩa thường thì vẫn dịch.
- Dịch: loại vật phẩm, tên nhiệm vụ, tên quái thường, thuật ngữ cơ chế, tên cơ chế league.

## Mã game (bắt buộc giữ nguyên)
- `{0}`, `{1}`, `{}`, `{0:+d}`, `<<xbox_button_a>>`, `<continue>`: giữ đủ số lượng, được đổi vị trí trong câu.
- `<tag>{nội dung}` và `<tag>{{nội dung}}`: giữ thẻ và số ngoặc, chỉ dịch nội dung.
- `[Key|chữ]`: giữ nguyên `Key`, chỉ dịch phần sau `|`.
- `[Key]`: đổi thành `[Key|chữ tiếng Việt]`. Ví dụ `[Fire] Damage` -> `sát thương [Fire|Lửa]`; `[Hit|Hits]` -> `[Hit|đòn đánh]`. Nếu giữ tiếng Anh thì để nguyên.
- Không thêm hay bớt mã. Giữ nguyên số lượng `@` trong dòng chỉ số (`Nhãn@{0}%`).
- `\n` trong file lô là xuống dòng. Giữ số dòng với chỉ số và UI; với lore có thể ngắt dòng lại cho tự nhiên.
- Dòng chỉ số không dùng dấu ngoặc kép `"`.
- `{từ}` trong lời thoại là nhấn mạnh: có thể giữ quanh từ tương ứng.

## Văn phong
- UI, chỉ số, mô tả: trung tính, gọi người chơi là "bạn".
- Thoại và lore: giọng cổ phong, trang nghiêm. Mặc định NPC xưng "ta", gọi người chơi là "ngươi"; người chơi xưng "ta", gọi NPC là "ngươi". Điều chỉnh theo quan hệ và giữ nhất quán cho từng nhân vật.
- Nếu cả chuỗi là tên riêng hoặc không cần dịch, ghi `=`.
