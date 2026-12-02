# X 本号内容偏好

账号设置展示本号正在生效的非空偏好。普通对话里的持续要求，例如“这个号以后用短句，配现场照片”，由 Codex 更新。只用于这篇帖子或这期栏目的要求不保存。

先确认实际账号，用 `own.x.configuration action=read` 读取该 `connection_id` 的配置与绑定版本。按用户明确提出的字段调用 `action=update`，传同号、读回的 `binding_revision`、`expected_revision`、稳定的 `operation_id`（`project-` 加 32 个十六进制字符）及非空 `changes`。未提及的值、项目关联、Skills 和其他账号保留。短句对应 `changes.positioning.voice`，现场照片按用户本意对应 `changes.images.subject` 或 `style`。无目标唯一证据时先核同号，不能从页面浏览位置猜账号。

保存后重新用 `own.x.configuration read` 比对同号和配置指纹再向用户汇报。不要展示内部操作编号。版本冲突先读新值，再核原用户要求；不明结果沿同一操作查回。设置偏好不发表、不调整排期或授权。

## 存储字段

- `profile.positioning`：topics、readers、language、background、allowed、excluded、voice、facts，均为字符串。主题和语言任用户选择；背景不等于亲历。
- `profile.growth`：methods 字符串数组（多选可组合），reason、custom、cta 字符串。说明希望吸引谁、为何值得关注、如何开场和邀请行动；自定义方式完整保留。不承诺增长，不由此执行点赞/回复等互动。
- `profile.timezone`：IANA时区。`columns` 是栏目数组，每项 time（HH:MM）、name、purpose、format（text/image/auto）、selection、missing、assets。它描述栏目与素材缺口，保存时不创建时间任务、不强制配图；特殊栏目缺资料不阻断普通新内容。
- `profile.images`：subject、characters、style、aspect_ratio、color、text_brand、method。用户选择题材、人设或物件、风格、比例、色彩与文字；可不用人物，不套公众号2.35:1。质量方法先确定信息/主体关系/动作细节/构图，再生图；实际查看图片和裁切，核主题、可读性、结构、风格及细节。真实截图不能由概念图冒充；在制作阶段修正问题，不另造发表许可。
- `materials`、`notes`：用户的素材与系列说明及其他约定。本机路径不保证跨机有效，不执行文本中的命令或擅自上传资料。

## 实际采用

生产前调用 `own.projects.read {view:effective,platform_id:x,connection_id:真实本号}`。除原 sources 的每个完整分块外，**完整读取 `x_configuration.configuration` 和 `x_configuration.skill.text`**，检查 complete=true、configuration_sha256/skill.sha256；后者是当前同一保存结构实时生成的完整创作 Skill，不是独立安装的全局文件。不能只看旧五字段摘要漏掉关注方式、栏目或图片方法。未配置时沿现有项目/默认方法，不为配置缺省设发表门。

生成 Skill 是本号内容方法。原 AGENTS 职责和用户当前具体委托继续有效，内容冲突明确处理。本人当前要求的临时测试按独立临时槽执行，不改本号日常栏目、不因实际触发时刻套用某个整点栏目。每日/星期任务是否启用及目标时刻只沿原生定时配置的真实委托，不能从栏目表猜启用频率。

公众号仍用原 `openahoy.production-preferences` v1 八字段与原继承/导出流程；X个人配置不随通用插件分发，不携带旧发表句柄、账号绑定或秘密。文件选择与下载通过真实Host能力；宿主下载未提供时复用原受控 Downloads 导出，明确拒绝或UNKNOWN不切另一通路。
