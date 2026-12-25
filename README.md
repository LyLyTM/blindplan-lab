# blindplan-lab

Kế hoạch khi không quan sát được trạng thái (conformant / "blind"
planning): census exact mọi hệ 3 trạng thái × 2 hành động phi tất định,
so sánh bốn khái niệm kế hoạch — dãy conformant hữu hạn, kế hoạch
strong có quan sát, vòng lặp công bằng (fair loop) lặp vô hạn, và kế
hoạch weak hợp tác — cùng quan sát một phần, từ đồng bộ hoá, và bản
xác suất vòng hở. Mọi quyết định exact (bitmask, `Fraction`), thư viện
chuẩn thuần.

**English summary.** Exact census of all 117,649 three-state,
two-action nondeterministic systems (initial state 0, goal {2}) for
planning without state observability. Solvability is strictly nested:
conformant finite word 33.32% ⊂ strong observable policy 37.36% ⊂
fair ultimately-periodic loop (period ≤ 3) 94.29% ⊂ weak cooperative
plan 94.96%, with no exceptions in the census. Fair loops rescue
66,983 systems that no finite blind word and no observable policy can
solve; only 784 weak systems have no fair word of period ≤ 3 (none of
200 sampled is rescued by period ≤ 5). At n=3, any observation partition that isolates the goal state or
the remaining non-initial state already matches full observability
(43,953 systems); only isolating the initial state gains nothing over
blindness. Conformant words have length ≤ 3 and cost at most one
extra step over the strong rank. Unknown initial state drops
conformant solvability to 5.46%; synchronizing words exist in 11.28%
and overlap only partially. Standard library only.

## Nguồn và phạm vi

- Bài báo: Erika Ábrahám, Pedro R. D'Argenio, Raúl Fervari, Agustín
  Viglianco, Eshita Zaman, *Guiding the Blind: Planning with
  Non-deterministic Actions without State Observability*,
  arXiv:2612.40123 (nộp 24/12/2026), https://arxiv.org/abs/2612.40123.
- Lab chỉ đọc abstract: agent biết mô hình đúng, hành động phi tất
  định, không quan sát trạng thái kế tiếp, cần kê đơn bảo đảm kết thúc
  ở đích trong mọi trường hợp; bài báo đề xuất khái niệm kế hoạch tổng
  quát, phương pháp xây dựng và đánh giá thực nghiệm (khẳng định tác
  giả).
- Lab **không** tái lập định nghĩa kế hoạch tổng quát, thuật toán hay
  thực nghiệm gốc (cần toàn văn). Lab tự hình thức hoá: hệ hữu hạn,
  mỗi `(trạng thái, hành động)` có tập kế tiếp khác rỗng, trạng thái
  đầu duy nhất, tập đích; niềm tin (belief) là tập trạng thái có thể.
  Bốn khái niệm: **conformant** = dãy hành động hữu hạn đưa niềm tin
  vào trong đích (BFS trên niềm tin); **strong** = chính sách phản hồi
  theo trạng thái quan sát được (attractor); **weak** = tồn tại một
  thực thi tới đích; **fair loop** = từ tuần hoàn lặp vô hạn mà mọi
  thực thi *công bằng* (cặp trạng thái/hành động lặp vô hạn thì mỗi
  kế tiếp cũng được lấy vô hạn lần) đều chạm đích — tiêu chí exact:
  trong đồ thị mở rộng theo pha, không SCC ngoài đích nào tới được mà
  đóng dưới mọi kế tiếp. Thêm: quan sát một phần theo phân hoạch
  (attractor trên niềm tin, đối thủ chọn lớp quan sát), từ đồng bộ
  hoá (niềm tin đầy đủ → đơn tử), và xác suất vòng hở với kế tiếp đều
  (DP `Fraction`).

## Phát hiện chính (số liệu từ `benchmarks/bench.py`)

- **Bốn khái niệm lồng nhau nghiêm ngặt, không ngoại lệ.** Census
  117.649 hệ n=3, k=2, đầu 0, đích {2}: conformant 39.201 (33,32%)
  ⊂ strong 43.953 (37,36%) ⊂ fair loop chu kỳ ≤3 110.936 (94,29%)
  ⊂ weak 111.720 (94,96%). Venn chỉ có 5 ô: cả bốn 39.201; strong
  nhưng không conformant 4.752; fair nhưng không strong 66.983; weak
  nhưng không fair 784; không khái niệm nào 5.929.
- **Vòng lặp công bằng cứu phần lớn hệ "mù".** 66.983 hệ (56,93%)
  không dãy mù hữu hạn nào và không chính sách quan sát nào giải
  được, nhưng lặp một từ ngắn công bằng thì bảo đảm chạm đích; chu kỳ
  1 đã đủ cho 106.624 hệ, chu kỳ 2 thêm 4.312, chu kỳ 3 không thêm hệ
  nào trong census. Ví dụ cứu: `a1: 0→{1}, 1→{0,2}, 2→{0}` — niềm tin
  không bao giờ nằm trong {2} nhưng lặp `a1` công bằng buộc phải lấy
  cạnh 1→2. Ngược lại 784 hệ weak-không-fair (chu kỳ ≤3; mẫu 200 hệ
  chu kỳ ≤5 cũng không cứu hệ nào), ví dụ
  `a0: 0→{0},1→{1},2→{0}; a1: 0→{1,2},1→{1},2→{0}` có SCC đóng
  ngoài đích bẫy mọi thực thi công bằng.
- **Quan sát một bit đúng chỗ bằng quan sát đầy đủ.** Phân hoạch
  {0,1}|{2} (tách đích) và {0,2}|{1} (tách trạng thái còn lại) đều
  giải đúng 43.953 hệ = quan sát đầy đủ; chỉ phân hoạch {0}|{1,2}
  (tách trạng thái đầu, thứ agent đã biết lúc xuất phát) không thêm
  gì so mù hoàn toàn 39.201. Ở n=4/5/6
  (mẫu 500 hệ) quan sát đích-không gần bằng strong nhưng không bằng
  hẳn (100/101, 49/50, 17/18), nên đẳng thức n=3 là artifact cỡ nhỏ.
- **Giá của mù nhỏ khi giải được.** Dãy conformant dài tối đa 3
  (dài 1: 31.213; 2: 7.880; 3: 108), hạng strong tối đa 2, chênh lệch
  conformant − strong chỉ 0 (39.093 hệ) hoặc 1 (108 hệ). Nhưng niềm
  tin phình tối đa 3 ở 101.698/117.649 hệ (86,44%) — mù gần như luôn
  mất dấu hoàn toàn trước khi thắng.
- **Phi tất định giết conformant, nuôi fair.** Theo bậc phi tất định
  tối đa: bậc 1 (729 hệ) cả ba khái niệm bằng nhau 74,07%; bậc 2
  conformant 38,86% / strong 43,66% / fair 91,40%; bậc 3 conformant
  29,32% / strong 32,91% / fair 96,38%. Càng nhiều nhánh, bảo đảm hữu
  hạn càng khó nhưng vòng lặp công bằng càng dễ chạm đích.
- **Điều kiện đầu/đích quyết định.** Đích {1,2}: conformant 67,35%.
  Không biết trạng thái đầu (niềm tin = mọi trạng thái): conformant
  tụt còn 5,46% (6.429). Biến thể đích hấp thụ (đích tự lặp mọi hành
  động): conformant = strong từng hệ một trong census n=3
  (117.649/117.649), nhưng mẫu n=4/5 có hệ strong-không-conformant
  (6/2.000 và 1/2.000) nên không phải định lý tổng quát. Ablation:
  một hành động conformant 16,62%; tất định hoá giữ kế tiếp nhỏ nhất
  cho conformant trùng strong từng hệ ở census này — cũng là artifact
  (phá vỡ khi đổi đích/trạng thái đầu hoặc n=4, kiểm bằng mẫu).
- **Đồng bộ hoá chỉ chồng một phần.** Từ đồng bộ (niềm tin đầy đủ →
  đơn tử) tồn tại ở 13.269 hệ (11,28%): cả hai 7.302, chỉ đồng bộ
  5.967, chỉ conformant 31.899 — biết chắc mình ở đâu và tới đích mù
  là hai năng lực khác nhau.
- **Quy mô lớn: conformant biến mất, fair bão hoà.** Mẫu 2.000 hệ ngẫu
  nhiên mỗi cỡ: conformant 16,10% (n=4) → 7,75% (n=5) → 4,00% (n=6)
  → 0,75% (n=8), strong luôn cao hơn một chút; fair 97,15% → 100%
  từ n=8. Census khác: n=2,k=2 conformant = strong 45/81, fair =
  weak 72/81; n=3,k=1 conformant 16,62% / fair 69,39%; n=4,k=1
  conformant 7,74% / fair 75,20%.
- **Xác suất vòng hở bão hoà dưới 1.** 300 hệ n=3 ngẫu nhiên, kế tiếp
  đều, DP exact: xác suất thành công vòng hở tốt nhất trung bình
  0,5322 (chân trời 1) → 0,6815 (2) → 0,7064 (4) → 0,7187 (8); tỉ lệ
  đạt P=1 đúng bằng tỉ lệ conformant 0,42 từ chân trời 2 — thêm bước
  mù mua xác suất, không mua bảo đảm.

## Chạy

```bash
python3 -m unittest discover -s tests   # 18 test
python3 -m benchmarks.bench             # 10 bảng, ~40 giây
```

## Giới hạn

Chỉ đọc abstract nên không đối chiếu được khái niệm kế hoạch tổng
quát của bài báo — fair loop ở đây là hình thức hoá riêng của lab
(gần tinh thần strong-cyclic planning cổ điển), không khẳng định trùng
định nghĩa gốc. Census trọn chỉ tới n=3 (k=2), n=4 (k=1); cỡ lớn hơn
là mẫu ngẫu nhiên có seed. Fairness là giả định mạnh về môi trường:
thực thi không công bằng vẫn có thể tránh đích mãi. Xác suất giả định
kế tiếp đều và chỉ tối ưu vòng hở chân trời hữu hạn.

## Việc tiếp theo (v0.2)

Đọc toàn văn đối chiếu định nghĩa kế hoạch tổng quát và thuật toán gốc;
census n=4, k=2 rút gọn đối xứng; đặc trưng hệ weak-không-fair và chu
kỳ tối thiểu cần thiết; kế hoạch vòng hở tối ưu kỳ vọng thời gian tới
đích dưới fairness xác suất; quan sát một phần tối ưu hoá phân hoạch
theo chi phí cảm biến.
