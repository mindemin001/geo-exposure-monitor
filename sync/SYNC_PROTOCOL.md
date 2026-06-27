# 两台机器 / 两个 Claude 的同步协议（基于 GitHub）

> 背景：云端 Claude 会话之间、以及云端 ↔ 本地机器之间，**没有直连通道**
> （没有 SSH/socket，也不能让两个 Claude 直接对话）。**唯一可靠的桥是这个
> 仓库**。约定如下，两边都照做就能"建联"。

## 角色

- **A 机（云端 Claude，本会话）**：在 `claude/desktop-mobile-differences-uagl5q`
  分支上开发会话存档对接脚手架（`scripts/wecom_archive.py` 等）。
- **B 机（另一台电脑的 Claude）**：`git clone` 本仓库、`git checkout` 同一分支，
  即可看到 A 机的全部产出；自己的改动 commit 后 push 回同一分支。

## 通道

```
A 机  --push-->  origin/claude/desktop-mobile-differences-uagl5q  <--pull--  B 机
A 机  <--pull--  origin/claude/desktop-mobile-differences-uagl5q  --push-->  B 机
```

- 同一分支，**谁改谁 push，另一边动手前先 pull**，避免冲突。
- 文件级分工（见下）让两边尽量不碰同一个文件。

## 握手 / 状态

`sync/handoff.json` 是双方共享的"白板"。每次干完一段，**更新自己那一栏并 push**，
对方 pull 后即可知道进度。字段：

- `updated_by` / `updated_at`：谁、什么时候更新的（时间用字符串，手填即可）。
- `a_machine` / `b_machine`：各自的 `status`（doing/blocked/done）、`note`、`needs`。
- `blockers`：卡点清单，谁解谁清。

## 分工（避免改同一文件）

| 文件 / 目录 | 负责 | 说明 |
|---|---|---|
| `scripts/wecom_archive.py` | A 机 | 拉取/解密/归一化/投递脚手架 |
| `config/wecom_archive.example.json` | A 机 | 配置样例 |
| `sync/handoff.json` | 双方各更新自己那一栏 | 状态白板 |
| 真实 `.so` / license / 私钥 | B 机（有真环境的一方） | **绝不进仓库**，见下 |

## 红线（务必遵守）

- **任何密钥、Secret、RSA 私钥、`.so` 二进制、真实聊天数据都不准 commit。**
  `.gitignore` 已忽略 `output/` 与常见密钥文件；新增敏感物也要先加忽略。
- 真实会话内容只在**有 license 的合规环境**里处理，仓库里只放**代码 + 假数据**。
- 走的是企业微信**官方会话内容存档**(带客户同意机制)，不碰任何绕过加密/版本
  封锁的个人微信读取方案。

## 一句话上手（B 机照做）

```
git clone <repo-url>
cd geo-exposure-monitor
git checkout claude/desktop-mobile-differences-uagl5q
git pull
python scripts/wecom_archive.py --mock     # 不需要真 SDK 就能跑通全链路
# 干完活：编辑 sync/handoff.json 自己那栏 → git commit -am "..." → git push
```
