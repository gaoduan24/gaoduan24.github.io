# 三值权重解包与 APB 性能监测

两个独立的设计实验。这里保留了 Python 基线和监测器 RTL 的测试版本，直接从这个目录就可以重跑网页上的实验。需要 Python 3.9 或以上版本和 Icarus Verilog（`iverilog`、`vvp`）。仅使用 Python 标准库。

## 三值权重与 SRAM 读口

[交互图与设计说明](https://gaoduan24.github.io/projects/ternary-sram/) · [原始架构模型](https://github.com/Duang-123456/Duang-123456/tree/main/projects/ternary-sram)

```sh
python ternary_sram.py --check
python sweep.py
python check_unpack.py
```

模型对每个 128 × 256 矩阵生成 16 个 INT8 输入向量。用同一组激励核对三种编码，输出应与整数点积一致。扫参的输出可与 [results.csv](results.csv) 对照。行打包按每行独立起始地址统计，包含尾字对齐，未计入行地址表、激活、预取、解码延迟和功耗。

[unpack32.sv](unpack32.sv) 面向固定的 32 权重块、64 位读口、每行 8 块。输入为编码器产生的合法字节流，低位字节在先。行末最后一个读字必须同时给出 `in_last`。输出每拍至多一块，最低两位对应第一个权重，00、01、10 分别代表 0、+1、−1。输入和输出均按 valid 与 ready 同时置位握手。低有效同步复位丢弃当前行，复位后从新行开始。

[testbench](tb_unpack.sv) 分别施加输入空隙与输出反压。检查输出、行尾、未握手期间的稳定性、缓冲上限和所有读字是否消费完毕。填充物为 0xA5。随机混合组一遍读取 837 字，核对 1,024 块，其中 614 块跨字。三组分布加 32 个边界行共 3,328 块。此处只验证功能。

## 单时钟 APB3 监测器

[波形回放与寄存器](https://gaoduan24.github.io/projects/apb-monitor/) · [原始监测器](https://github.com/Duang-123456/Duang-123456/tree/main/projects/apb-stream-monitor)

```sh
python verify.py --seed 23
python verify.py --seed 81
python check_windows.py
```

[verify.py](verify.py) 使用两个随机种子分别回归 8 位和 32 位计数器。每组 2,620 拍，跳过首次同步复位前的未定义值。参考模型对事件序列做分组统计，与 [RTL](stream_monitor.sv) 的累加器实现独立。

[check_windows.py](check_windows.py) 在 32 位计数器、CTRL=3、THRESH=4 下枚举八拍采样。0 代表空拍，1 代表传输，2 代表反压。对每个窗口清零、采样、快照，校验五个计数和 STATUS，同时核对 IRQ、PREADY、PSLVERR。3⁸ 个窗口共读取 39,366 次，其中 297 个窗口触发中断。采样穷举包含主动发送端未必会产生的信号组合，验证范围限于旁路观察逻辑。

运行 `python check_windows.py --export ../assets/samples.js` 可重新生成网页使用的读回记录。按八拍事件组成的三进制数查表，每项五位依次表示传输、反压、空拍、最长连续反压和告警。周期数固定为 8，生成时已校验。
