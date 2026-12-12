# Jiusera 0.7.159 官网原槽升级

本指引供已装 Jiusera 0.7.158 的 Apple 芯片 Mac 使用。等发行岗独立发送当前发行公钥指纹，并在官网确认 0.7.159 已开放后再执行。已有插件可同槽直升，无需 GitHub、逐版升级、重绑或开发机文件。

## 同槽升级

1. 在实际承载 Jiusera 的 Mac 上，用现有系统用户和 Codex 数据目录操作。用 `uname -m` 确认 `arm64`。先核对当前启用的 `wechat-ecosystem@原市场名` 和原更新回执。若有在途或结果未知的安装，先查同一请求。
2. 向发行岗取得通过独立渠道送达的发行公钥 SPKI SHA-256 指纹，值应为 64 位小写十六进制。公钥原字节从[官网发行信任文件](https://www.readysteadysound.com/jiusera/updates/release-trust.js)的 `publicKeySpki` 字段取得。下方程序会把它读成数据并还原为 PEM。官网文件里同时公布的指纹可以辅助核对，命令使用的期望值只能来自发行岗的独立通知。
3. 使用本机已受 Jiusera 支持的 Python 3.14。把下方首行引号内的占位文字换成发行岗独立送达的指纹，再原样执行整段命令。程序只请求官网的固定公钥、引导和分离签名入口。指纹通过后才下载脚本，签名通过后才启动脚本。引导随后读取官网签名清单，从北京 OSS 下载并核验安装包。

```sh
jiusera_expected_fingerprint='在这里填入发行岗独立送达的64位小写指纹'
python3.14 -I -B - "$jiusera_expected_fingerprint" <<'PY'
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from textwrap import wrap
from urllib.request import HTTPRedirectHandler, Request, build_opener

expected = sys.argv[1]
if re.fullmatch(r"[0-9a-f]{64}", expected) is None:
    raise SystemExit("请填入发行岗独立送达的 64 位小写指纹。")

base = "https://www.readysteadysound.com/jiusera/updates/"
version = "0.7.159"

class FixedOrigin(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = build_opener(FixedOrigin())

def fetch(path, limit):
    url = base + path
    with opener.open(Request(url, headers={"Cache-Control": "no-cache"}), timeout=30) as response:
        if response.status != 200 or response.geturl() != url:
            raise SystemExit("官网固定文件地址校验失败，已停止。")
        raw = response.read(limit + 1)
    if not raw or len(raw) > limit:
        raise SystemExit("官网文件大小异常，已停止。")
    return raw

prefix = b"export const releaseTrust = Object.freeze("
trust_file = fetch("release-trust.js", 32768).strip()
if not trust_file.startswith(prefix) or not trust_file.endswith(b");"):
    raise SystemExit("官网公钥记录格式异常，已停止。")
record = json.loads(trust_file[len(prefix):-2])
encoded = record["publicKeySpki"]
spki = b64decode(encoded, validate=True)
if b64encode(spki).decode("ascii") != encoded:
    raise SystemExit("官网公钥编码异常，已停止。")
if sha256(spki).hexdigest() != expected or record.get("publicKeySha256") != expected:
    raise SystemExit("发行公钥指纹与独立收到的指纹不一致，已停止。")

boot = record.get("bootstrap") or {}
if boot.get("version") != version:
    raise SystemExit("官网未开放本版迁移，已停止。")
relative = f"releases/{version}.bootstrap.py"
script_bytes = fetch(relative, 65536)
if sha256(script_bytes).hexdigest() != boot.get("sha256"):
    raise SystemExit("引导脚本摘要不一致，已停止。")
signature_bytes = fetch(relative + ".sig", 72)

with tempfile.TemporaryDirectory(prefix="jiusera-verified-") as tmp:
    work = Path(tmp)
    public_key = work / "release-public.pem"
    script = work / f"{version}.bootstrap.py"
    signature = work / f"{version}.bootstrap.py.sig"
    public_key.write_text(
        "-----BEGIN PUBLIC KEY-----\n"
        + "\n".join(wrap(encoded, width=64))
        + "\n-----END PUBLIC KEY-----\n",
        encoding="ascii",
    )
    script.write_bytes(script_bytes)
    signature.write_bytes(signature_bytes)
    subprocess.run(
        ["/usr/bin/openssl", "dgst", "-sha256", "-verify", str(public_key),
         "-signature", str(signature), str(script)],
        check=True, timeout=10,
    )
    raise SystemExit(subprocess.call([sys.executable, "-I", "-B", str(script), "--version", version]))
PY
```

可分别核对[引导程序](https://www.readysteadysound.com/jiusera/updates/releases/0.7.159.bootstrap.py)、[分离签名](https://www.readysteadysound.com/jiusera/updates/releases/0.7.159.bootstrap.py.sig)及[北京 OSS 固定包](https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.159/openahoy-0.7.159-macos-arm64.zip)。完整的 [Jiusera 官网升级入口](https://www.readysteadysound.com/jiusera/updates/#migration)可在浏览器查看。官网文件缺失、验签失败或网络不可达时，先保留原槽和回执。

4. 读取 `INSTALLED_RELOAD_REQUIRED` 后，在当前业务安全结束时重开实际承载 Jiusera 的 Codex。核对 MCP `serverInfo.version=0.7.159`，用原更新请求 ID 在 `wce.ui.updates.install` 的 `status` 中确认 `LOADED`。如果安装结果未知，查询同一请求。
5. 如需软件回退，确认业务空闲后，从已加载的 0.7.159 包运行随包 `scripts/website_update.py --rollback 0.7.158 --request-id 原升级请求ID`。回退复用已核验并保留的同一市场、插件 ID 和前版包，无需联网。看到 `ROLLED_BACK` 后重开并核对实际 MCP 版本。

当前没有 Jiusera 插件的 Mac 可参考安装指引中的现有手动安装方式。原槽升级请使用本页。

## 历史版本指引

## 0.7.140 官网首次迁移

用 [0.7.140 固定更新原件](https://github.com/Jiusera/Jiusera-Releases/releases/download/v0.7.140/UPDATE_PROMPT.md)核对当次适用版本、回退目标及原回执。

以下步骤适用于所列历史发行。执行历史指引前先核对其所列目标及实际市场。

当前发行从 Jiusera 官方仓库读取。保留已装插件的原市场与 ID。

Jiusera 是产品名称；OpenAhoy 是其中的平台账号与内容运营模块。现有安装继续使用原插件 ID 和市场。

在管理页点「检查更新」。看到最新稳定版后点「立即升级」。如果旧界面升级停在 #14 或 #16、返回 `UPDATE_PACKAGE_INVALID` 或 `UPDATE_OLD_CACHE_RETENTION_FAILED`、出现安装未完成，或旧目录含 Python 运行缓存，优先用下文的保全升级入口。缓存状态未知时也先用这一入口核对。将下面的请求发给安装 Jiusera 的本机 Codex：

> 请把这台电脑已安装的 Jiusera 插件同槽更新到公开最新稳定版。先在本机核对唯一启用的原插件槽，按其市场查询插件清单，核对原 ID、版本、来源、ref、原升级回执及业务是否空闲。按本文件核对正式发行与固定标签，优先使用该版本已核源码中的恢复命令调用官方 Codex CLI。保留原市场、缓存、账号、钥匙串、规则、排期、草稿、素材和原回执。请核对实际安装和运行版本。无需清缓存、逐版安装或重绑。

运行本版时，可从设置页检查更新。检测到新版后，底栏语言按钮左侧会出现更新图标。看到升级回执后，在当前任务结束时按实际宿主提示重开一次。

若从 0.7.116 或 0.7.117 遇到 `CONNECTION_NOT_COMMITTED`，核对本次目标与原升级回执。验证 0.7.139 固定标签和完整运行清单后，从目标版本源码执行 `scripts/upgrade_existing.py --plugin-id wechat-ecosystem@原市场名 --version 0.7.139`。使用已启用的唯一原槽；保留原撤销标记与持久数据。若账号归属、活动或安装状态不可证，先查原回执。

## Apple 芯片 Mac · 从 0.7.138 或更早版本原槽恢复升级

> 发给运营机 Codex：请把这台 Apple 芯片 Mac 上唯一启用的 Jiusera 原插件槽升级到正式 0.7.139。保留原市场、插件 ID、账号、钥匙串、规则、排期、草稿、旧缓存和升级回执。先查询已在途的安装；只有旧下载已经失败或中断、且没有未核实的安装动作时，才从下述固定公开标签源码启动保全升级。使用新源码的下载器与原锁、在完成后重开实际承载 Jiusera 的 Codex，并核对新 MCP 运行版本及其原更新状态。请记录实际命令和结果。

1. 用 `uname -m` 确认是 `arm64`；本指引适用于 macOS。使用能通过官方 GitHub TLS 校验且受 Jiusera 支持的本机 Python 3.14。使用这台机器当前 Codex 的同一用户、同一 Codex 数据目录。判断账号时只检查元数据和原回执。
2. 从 Codex 的本机配置或官方列表找出唯一启用的 `wechat-ecosystem@市场名`，按实际市场执行 `codex plugin list --marketplace 实际市场名 --json`。保留这个名称和来源。先在原界面查询本次升级结果，或按第 4 步用新脚本只查原回执。
3. 在 [正式 0.7.139 固定发行页](https://github.com/Jiusera/Jiusera-Releases/releases/tag/v0.7.139) 存在且 [官方 latest](https://github.com/Jiusera/Jiusera-Releases/releases/latest) 指向它后，从官方固定标签取回新源码。用 [稳定仓库身份](https://api.github.com/repositories/1456144456) 确认仓库为 Jiusera/Jiusera-Releases，并比较本地检出的提交与 [固定标签记录](https://api.github.com/repositories/1456144456/git/ref/tags/v0.7.139)。若为附注标签，比较该固定标签剥离后的提交。无需运营机有开发工作区。

```sh
set -e
repo=https://github.com/Jiusera/Jiusera-Releases.git
tag=v0.7.139
test "$(git ls-remote --get-url "$repo")" = "$repo"
recovery_dir="$(mktemp -d "${TMPDIR:-/tmp}/jiusera-07139.XXXXXX")"
git clone --depth 1 --single-branch --branch "$tag" "$repo" "$recovery_dir/source"
cd "$recovery_dir/source"
revision="$(git rev-parse "refs/tags/$tag^{commit}")"
printf 'Jiusera %s commit %s\n' "$tag" "$revision"
```


   如果从固定官方标签取源码的 clone 卡住，先结束旧 clone，然后在一个新的临时目录仅为该命令用 Git 的 HTTP/1.1 模式重试。固定仓库、标签、提交和包摘要仍需按原步骤核对。

```sh
# 仅在已结束原 clone 后重试。新目录与原目录独立。
set -e
repo=https://github.com/Jiusera/Jiusera-Releases.git
tag=v0.7.139
test "$(git ls-remote --get-url "$repo")" = "$repo"
recovery_dir="$(mktemp -d "${TMPDIR:-/tmp}/jiusera-07139-http11.XXXXXX")"
git -c http.version=HTTP/1.1 clone --depth 1 --single-branch --branch "$tag" "$repo" "$recovery_dir/source"
cd "$recovery_dir/source"
revision="$(git rev-parse "refs/tags/$tag^{commit}")"
printf 'Jiusera %s commit %s\n' "$tag" "$revision"
```

4. 仍在上一步的源码目录，按真实原槽替换下列 ID 后查询。已有原请求 ID 时，可在查询命令尾部加 `--request-id 原请求ID`。查询只核对原状态，不启动新的下载或安装。

```sh
plugin_id='wechat-ecosystem@实际市场名'
python3.14 -I -B scripts/upgrade_existing.py --plugin-id "$plugin_id" --status
```

   若返回 `CHECKING`、`DOWNLOADING`、`VERIFYING`、`STAGED`、`WAITING_FOR_IDLE` 或 `INSTALLING`，等待原请求，再查同一状态。若为 `INSTALL_UNKNOWN`，继续核对原请求与 CLI 的实际安装版本，先保留原槽。若已安装 0.7.139，只做下一步宿主读回。旧下载已确认以超时失败、已中断，或尚未发起升级时，执行：

```sh
python3.14 -I -B scripts/upgrade_existing.py \
  --plugin-id "$plugin_id" --version 0.7.139 --expected-revision "$revision"
```

   从这个新检出目录运行时，使用 0.7.139 源码中的新下载器。脚本核对官方稳定版、固定提交、发行元数据、ZIP 长度和 SHA-256、manifest 和全部 907 个文件，再用原更新锁、缓存保全流程及官方 Codex CLI 更新同一个槽。HTTPS、来源检查和原安装锁都保留。勿同时点旧界面的「重试升级」，也勿从原安装的旧版目录运行旧脚本。若固定标签或正式渠道仍不可达，保留原槽及失败记录。

5. 返回 `INSTALLED_RELOAD_REQUIRED` 或 `INSTALLED` 后，先用原市场的 CLI 清单确认磁盘已装 0.7.139。等当前业务结束，退出并重开实际承载 Jiusera 的 Codex。再用新插件的 MCP 初始化读回 `serverInfo.version=0.7.139`，通过管理页检查升级回执或查询该进程的 `wce.ui.updates.install` 的 `status` 读回 `LOADED`。脚本的 `INSTALLED` 只代表磁盘安装结果，不能替代实际宿主读回。若出现待核或原未知，沿原 ID 查证，避免重复发起。需要软件回退时沿同一市场和插件 ID 恢复 [公开 0.7.138](https://github.com/Jiusera/Jiusera-Releases/releases/tag/v0.7.138) 或 [兼容 0.7.138](https://github.com/Jiusera/Jiusera-Distribution/releases/tag/v0.7.138)，按下文回退步骤保全现有数据。

## 确认目标

此固定发行说明对应 0.7.139。执行下列升级前核对固定标签 v0.7.139 和该版清单。

1. 从 [GitHub 正式稳定发行](https://github.com/Jiusera/Jiusera-Releases/releases/latest) 读取正式版本，并核对 [该版本的发行元数据](https://github.com/Jiusera/Jiusera-Releases/releases/latest/download/RELEASE.json)。将版本与固定标签、Git 提交、该提交内的 `RELEASE.json`、ZIP SHA-256 和 `package-manifest.json` 对齐。源未同步或网络不通时保留原安装，重新查询同一官方入口。发现相同或更高的已装版本时只核对现状。
2. 先沿原回执查询进行中或结果未知的安装。发现已安装等待加载时按实际宿主提示重开一次。不要清除升级回执或恢复历史业务快照来使按钮可用。

## 已下载更新，安装未完成

旧版 0.7.105 至 0.7.107 若提示「更新已下载，安装未完成」或 `UPDATE_OPERATION_FAILED`，先核对原升级回执。由本机 Codex 从其数据目录的 `config.toml` 中定位唯一已启用的 `wechat-ecosystem@原市场名`，仅使用该登记名称查询。存在多个匹配项时保留现有安装并核对原槽归属。下列命令中的「原市场名」替换为实际值。

```sh
codex plugin list --marketplace 原市场名 --json
```

若原槽已为 0.7.139，核对清单与运行版本。若仍是旧版，请从已验证的公开固定标签 v0.7.139 源码目录执行保全升级。以签入原业务工作区的插件 ID 为准。

```sh
python3 -I -B scripts/upgrade_existing.py --plugin-id wechat-ecosystem@原市场名 --version 0.7.139
```

已进入安装阶段后遇到超时，先按原回执查询同一槽位，核实已安装版本和清单后再决定是否重试。

## 先保全旧缓存再升级

0.6.80 的更新进程可能拒绝合法的 Python 运行缓存。0.6.83 的更新进程还可能因读取文件改变访问时间而报缓存保全失败。遇到上述错误时，使用目标版本的脚本。从已核对的正式发行固定标签将源码检出到独立目录，核对其中的运行文件和清单，运行 `scripts/upgrade_existing.py`。参数使用官方清单查到的原插件 ID 和该次稳定版版本。以核对 0.7.139 为正式目标、原市场为专属公开市场为例：

```sh
python3 -I -B scripts/upgrade_existing.py --plugin-id wechat-ecosystem@openahoy-distribution --version 0.7.139
```

命令适用于专属公开市场、仍使用原 OpenAhoy 兼容 Git 仓库的同名专属市场和已支持的本机共享市场。共享市场使用实际查到的原插件 ID。恢复程序复用同一套更新锁、包验证和回执，调用官方 Codex CLI 更新原槽。原目录会保存在 Codex 数据目录的 `plugins/openahoy-retained-cache` 下，回退使用校验过的干净软件。宿主激活新版本后、旧路径恢复前，旧进程新启动可能短暂出现 `ENOENT`。脚本只有在恢复并核验旧路径后才返回成功回执。旧聊天的工具遇到启动失败时先等安装结束，再查看原请求状态。完成当前任务后重启 Codex，可加载新版工具。看到未知结果时先查原回执和官方安装清单。如果原市场或启用项缺失，先核对原来源、原 ref、原回执与已保全目录，交市场维护者用官方 CLI 恢复同一登记，结果确认后再继续。

## 已核对无需保全运行缓存的原市场更新

以下普通 CLI 步骤仅适用于已核实旧安装没有额外 Python 运行缓存的情况。Codex 激活新版时会清理旧版本目录。遇到 #14、发现缓存或无法核实缓存状态时，先用上面的保全入口。

- **专属公开市场** `openahoy-distribution`。确认市场只含 OpenAhoy，并保存原固定版本与回退依据。通过官方 Codex 的 marketplace remove / add 把该独占市场的登记切到已核对的公开固定标签，再执行 `codex plugin add wechat-ecosystem@openahoy-distribution`。旧登记跟着默认分支时，也可直接固定到目标版。保留固定旧 ref 的 marketplace upgrade 只会刷新那个旧 ref。
- **共享市场**。由该市场维护者只更新 OpenAhoy 一条来源，既有名称和其他插件保持不变。使用维护者更新后的源，再通过官方 Codex 对原 `wechat-ecosystem@原市场名` 安装一次。用户维护的本机市场可将这一条指向已完整核验、保留在市场根内的插件源目录，也可以使用固定公开 tag 和 Git SHA 的 `git-subdir`，插件路径为 `plugins/wechat-ecosystem`。保留原条目供回退。共享市场的远端登记沿该市场自己的维护通路更新。
- **旧私有来源**。旧源固定标签提供同一运行包。先核对原请求、市场和旧安装缓存。仍登记 `Jiusera/Jiusera-Distribution` 的专属市场使用上面的保全入口。相同标签须在兼容源可读，且包清单须与公开元数据一致。其他远端市场由原维护者更新 OpenAhoy 条目。继续使用原市场名和插件 ID。

完成后用同一原市场的 `codex plugin list --marketplace 原市场名 --json` 与标准 MCP 启动回读目标版本，再核对管理页关于页面的当前运行版本。回退前先核对升级、排期、令牌刷新和发表的原回执，保留现有账号与业务资料，仅沿相同市场和插件 ID 回退软件到已验证版本。专属公开或兼容 Git 市场通过官方 marketplace remove / add 在原仓库切回原固定标签，再为同一插件 ID 执行 plugin add。共享本机市场将原条目指回已验证的干净来源，再安装同一个 ID。本版固定软件回退目标为 0.7.138。沿原市场和插件 ID，选用已验证的 [公开 v0.7.138](https://github.com/Jiusera/Jiusera-Releases/releases/tag/v0.7.138) 或 [兼容 v0.7.138](https://github.com/Jiusera/Jiusera-Distribution/releases/tag/v0.7.138)。

回退到 0.7.138 时保留账号、规则、稿件、作品、素材和原回执。人物图、原件路径和镜头引用仍可读。形象分类、档案与衣饰扩展保存在项目内，恢复本版后继续显示。已保存的润色记录和项目数据保留。

回退到 0.7.138 时保留原绑定、旧直连移除记录与原发帖回执。0.7.138 保留定时任务的原查重支持。回退前暂停相关排期，恢复所需版本后核对原账号、原任务和已绑定的查重规则再继续。

回退软件时保留已准备的人物演练单。重新载入 0.7.139 后可查看原单及其实际状态。原始媒体与资产预览缓存分别保留。

## OpenAhoy 公众号逐号重新绑定

1. 按本文升级原市场的同一个插件。等安装完成，重开 Codex，确认 Jiusera 插件正在运行 0.7.139，再进入「公众号配置」。
2. 保留现有卡片。从要重新授权的原卡点「⋯ → 重新绑定」。OpenAhoy 会检查工作区并为该卡准备微信官方扫码。已有在途授权时继续原请求。如果浏览器未自动打开，使用弹窗里的「打开微信扫码」。
3. 请这张卡对应公众号的管理员用微信扫码。Jiusera 自动核对原请求并更新本号账号卡。如浏览器留在结果页，先等候五秒倒计时。需要手工确认时，回到原弹窗点「检查授权结果」。保留原连接、创作规则、项目和模板。
4. 如对话提示原工作区凭据丢失或资格受限，保留原工作区与卡片，把卡名、版本和具体错误提供给支持。授权二维码和链接留在官方浏览器及原弹窗。如授权结果暂未确定，从原卡检查原请求。

## 国内平台接口连接

在 OpenAhoy 选择公众号、抖音或小红书，打开「平台设置 → 接口连接」。默认直连，已明确保存的「跟随系统」或「直连」会保留。旧版曾把「跟随系统」存为空，历史空值使用新默认。公众号和抖音的受管 HTTP 请求在下次请求生效；小红书在下次打开插件专用浏览器时生效。此设置不接管其他浏览器及系统 VPN。

## GitHub 迁址后的原槽恢复

0.7.125 的更新器固定使用旧 GitHub 地址，并拒绝改名后的重定向。若原界面查不到新版，先核对仓库固定身份及 [v0.7.126 发行说明](https://github.com/Jiusera/Jiusera-Releases/releases/tag/v0.7.126)。公开仓库 ID 为 1456144456，兼容私有仓库 ID 为 1449965686，组织 ID 为 355684321。使用数值仓库 API 核对当前地址和标签。

从已核对的 v0.7.126 固定源码目录按该固定标签的 UPDATE_PROMPT.md 执行保全升级命令，使用原插件 ID。软件回退至 0.7.125 前先暂停可能读取 X 的自动任务，0.7.125 未包含本次费用拦截。

### 恢复原工作区的微信扫码

若提示钥匙串不可读，请先解锁登录钥匙串，在同一公众号选择「重新检查工作区」。Homebrew 更新后若问题持续，可由安装维护人员核对原工作区获准使用的 Python 次版本，以及该版本的受信解释器是否仍可用。

Jiusera 成功读取原工作区凭据后，会在当前用户的 `~/.wce/wechat-python-minor` 保存所用 Homebrew Python 次版本。升级前创建的工作区可能没有这项记录。仅在文件尚不存在且已核实原版本时，由维护人员创建此文件（仅一行原次版本，例如 `3.14`，以换行结束，权限 0600）。已有文件保留原值。版本不明时，请联系 Jiusera 支持核对原运行时。退出并重新打开承载 Jiusera 的 Codex，核实新进程的解释器。若原解释器已移除，或同一次版本的补丁更新改变了钥匙串认可的程序身份，即使版本号一致也可能被拒绝。须恢复原受信安装，或由本人通过系统支持的方式处理原条目的授权。直接启动 Jiusera 时也可用 `OPENAHOY_PYTHON` 指定完整解释器路径。后台仍按系统钥匙串的原访问权限读取。
