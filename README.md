# Palindrome Sprint：精确回文计数器

[![make.fun bounty](https://make.fun/badge/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1.svg)](https://make.fun/bounty/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1)
[![rank](https://make.fun/badge/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1/YUYU276/palindrome-sprint-20261211/rank.svg)](https://make.fun/bounty/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1/leaderboard)
[![reward](https://make.fun/badge/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1/YUYU276/palindrome-sprint-20261211/reward.svg)](https://make.fun/bounty/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1)

离线作品，未报名、未提交。运行文件只有根目录 `main.py`；Python 3.13 标准库，不依赖数据文件、扩展模块或网络。仓库里的测试和基线不被运行程序调用。

## 输入与输出

在评测器挂载好目录后执行 `python3.13 main.py`。它读取唯一的 `/input/<id>.in`，以相同的 `<id>` 写入 `/output/<id>.out`，不读 stdin，不写 stdout。输入为 1 至 120,000 行，每行为无前导零的十进制整数，范围是 0 到 10¹²（含）。每个输入对应一行 ASCII 十进制计数，顺序和重复项都保留，最后有一个 LF。

计数包括 0 和 N 本身（若 N 是回文）。例如 0、9、10、100、1,000,000、10¹² 的计数依次为 **1、10、10、19、1,999、1,999,999**；输出文件本身不加千分位。

## 算法

设 N 有 d 位，k = ⌊d/2⌋，p 是前 d-k 位组成的整数。每个同长度回文由它的这个前缀唯一决定，前缀越小，整个回文也越小。计入所有较短回文后，以 p 为前缀的回文在从 0 开始的列表中的**序号（从 1 起）**恰为 p + 10ᵏ：

- 偶数长度 2k：更短回文有 11 × 10ᵏ⁻¹ − 1 个（k ≥ 1），首个前缀为 10ᵏ⁻¹。
- 奇数长度 2k+1：更短回文有 2 × 10ᵏ − 1 个（k ≥ 1），首个前缀为 10ᵏ。单个数字直接计为 N+1。

因此，如果前 k 位的倒序严格大于实际的后 k 位，就从序号减 1；否则不减。严格比较保留恰好等于 N 的回文。

短文件逐数计算。对批量输入，同位数的多行按列处理：每一行占 Python 大整数中的一个字节，各字节同时做镜像比较和十进制借位运算。比较式每一字节的中间值保持在 6 至 25，不会进位到相邻行。混合位数分批计算后恢复输入顺序。处理时间与总输入数字数成正比；计入整文件读写缓冲的空间与文件大小成正比。不枚举回文，不保存 N 的答案表，也不根据测试文件名或样例预测答案。

## 复验

获取[官方公开测试包](https://make.fun/c/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1/kit)，将其保存为 `/path/to/kit.tgz`。下列测试只读取指定的八个输入/答案成员，并校验 SHA-256，不执行测试包里的脚本；真实样例没有被塞进源码包。如果不给 `--kit`，只运行自建用例。

```sh
python3.13 -B tests/test_counter.py --kit /path/to/kit.tgz --driver bwrap
python3.13 -B tests/benchmark.py --kit /path/to/kit.tgz --driver bwrap --pin --rounds 11
```

Linux 的 `bwrap` 模式运行真正的 `/usr/bin/python3.13` 命令，把独立测试目录挂载到 `/input` 和 `/output`，并在启动解释器前关闭 stdin。其他机器可将测试选项换为 `--driver portable` 核对算法和文件协议（临时路径调用同一个 main，不模拟官方容器）；基准使用 POSIX 子进程 CPU 统计，`--pin` 仅适用于支持 CPU 亲和性的系统。

**已验范围：** CPython 3.13.5，4 个官方用例（含 120,000 行练习集）和 30 个自建用例，共 1,699,145 行。每个用例开启两个全新的进程，输出内容和文件名均核对；两次均逐字节相同。独立真值一部分来自从 0 穷举到 1,000,000 的字符反转判断，另一部分来自从内向外包裹数字、枚举完整合法域内 1,999,999 个回文后做二分查找；两者都不用待测的排名公式。覆盖回文的前一数/本身/后一数、跨位边界、借位、13 位上限、重复和打乱顺序。官方练习输出 SHA-256：
`df1d74c693bdb5b82875cf154cf183ca9bc7fee7fd278ad603f49de9d7ee8807`。

### 本机基准，不是官方成绩

Linux x86_64、CPython 3.13.5，同一允许的 CPU 核；每种程序预热 1 次，再交替次序运行 11 轮，包含解释器启动和文件 I/O。每轮先删除上次输出，再逐字节对照独立答案。基线是同包 `tests/scalar_baseline.py`：预先算好各位数的切片位置与数学偏移，逐数比较前缀镜像；不是刻意使用的暴力算法，也不是官方基线。数字为子进程 CPU（用户态 + 系统态）中位数，含相同的文件挂载启动开销，不扣官方空程序对照。

| 各 120,000 行 | 本程序 CPU | 本地逐数基线 CPU | 基线 / 本程序 |
| --- | ---: | ---: | ---: |
| 官方 p2-practice，12 位 | 20.307 ms | 47.465 ms | 2.34× |
| 自建混合位数 | 36.746 ms | 49.021 ms | 1.33× |
| 自建从 0 连续至 119,999 | 22.725 ms | 45.193 ms | 1.99× |

[官方规则与说明](https://make.fun/api/competitions/u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1)规定短测限 0.6 秒、大测限 2.2 秒（含启动），仓库限 1 MiB。必须通过全部隐藏测例后才有机会按 CPU 排名。上述结果不是官方隐藏测试、排位、获奖预测或参赛资格证明。
