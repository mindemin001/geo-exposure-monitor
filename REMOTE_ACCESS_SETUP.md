# 远程访问：在中国用笔记本，读取/操作日本台式机（含跑 Claude CLI）

> 目标：人在中国（用联通 Japan-IP VPN），笔记本 SSH 进日本台式机，
> 让 **Claude Code CLI 跑在台式机上**，原生读写台式机的所有文件。
> 两台都是 Windows。台式机保持常开。

## 为什么需要 Tailscale（联通 VPN 还不够）

- **联通 Japan-IP VPN** 解决「跨境/GFW」：笔记本出口在日本，连日本稳。
- **Tailscale** 解决「台式机在家庭路由器后、无公网固定 IP」(NAT)：不用端口转发就能点到它。
- 两个互补，一起用最稳。

---

## A. 走之前，在【日本台式机】上做（一次性）

### 1) 装 Tailscale 并登录
tailscale.com 下载 Windows 版 → 用账号登录 → 查这台机器的私有 IP：
```powershell
tailscale ip -4        # 得到 100.x.y.z，台式机的固定私有地址，记下来
```

### 2) 开启 Windows 自带 SSH 服务端（管理员 PowerShell）
```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType 'Automatic'      # 开机自启
```

### 3) 装 Claude Code CLI（先装 Node.js LTS：nodejs.org）
```powershell
npm install -g @anthropic-ai/claude-code
claude        # 首次运行按提示登录 Claude 账号
```

### 4) 永不休眠 + 断电自启（管理员 PowerShell）
```powershell
powercfg /change standby-timeout-ac 0     # 永不睡眠
powercfg /change monitor-timeout-ac 0     # 屏幕可关，机器不睡
powercfg /hibernate off                   # 关休眠
```
再进**主板 BIOS** 把 "Restore on AC Power / 来电自启" 设为开（日本跳电能自己回来）。

---

## B. 回国后，在【笔记本】上做

1. 先连**联通 Japan VPN**。
2. 装 **Tailscale，用同一账号登录** → 两台机器互相可见。
3. SSH 进台式机：
   ```powershell
   ssh 台式机用户名@100.x.y.z
   ```
4. 连上后命令都跑在台式机上，进目录运行 `claude`：
   ```powershell
   cd 要干活的目录
   claude
   ```
   → 这个 Claude 跑在台式机上，能原生读写台式机所有文件。

---

## C. 安全：密钥免密 + 关密码登录（建议）

1. 笔记本生成密钥：`ssh-keygen -t ed25519`
2. 把公钥（`id_ed25519.pub` 内容）放到台式机：
   `C:\ProgramData\ssh\administrators_authorized_keys`
   ⚠️ Windows OpenSSH 的坑：**管理员账号用这个文件，不是用户目录下的 `.ssh\authorized_keys`**。
   文件权限只保留 Administrators + SYSTEM：
   ```powershell
   icacls "C:\ProgramData\ssh\administrators_authorized_keys" /inheritance:r
   icacls "C:\ProgramData\ssh\administrators_authorized_keys" /grant "Administrators:F" "SYSTEM:F"
   ```
3. 验证免密能登录后，编辑 `C:\ProgramData\ssh\sshd_config` 设：
   ```
   PasswordAuthentication no
   ```
   重启服务：`Restart-Service sshd`

---

## 排错速查

| 现象 | 处理 |
|---|---|
| `ssh` 连不上 | 确认两台 Tailscale 都在线（`tailscale status`）；台式机 `Get-Service sshd` 是否 Running |
| 连上要密码、密钥不生效 | 八成是 `administrators_authorized_keys` 路径/权限错（见 C-2） |
| 台式机睡过去连不上 | 重核 A-4 的 powercfg；笔记本电源计划也别让网卡休眠 |
| 跨境很卡 | 确认联通 Japan VPN 已连；Tailscale 走中继时延迟高，可在管理台开 DERP 就近节点 |
