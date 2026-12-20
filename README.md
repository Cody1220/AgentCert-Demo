# AgentCert 数字员工上岗测评

AgentCert 是一套面向 OpenClaw.NET 数字员工的评估工具。出题 Agent 根据岗位和测试条件生成任务，受评员工执行任务，评分 Agent 对照行为量表和核验回执给分，报告 Agent 总结表现和易错情境。

## Windows 一键安装

1. [下载 ZIP](https://github.com/Cody1220/AgentCert-Demo/archive/refs/heads/main.zip)，右键全部解压到较短的本地路径，例如 D:\AgentCert。请勿直接在压缩包内运行。
2. 双击 **Install-AgentCert.bat**。首次安装需要联网访问 GitHub、NuGet，缺少 Python 或 .NET 10 SDK 时会通过 WinGet 安装并接受相应安装协议。如出现系统授权提示，请核对发布者后确认。
3. 等待浏览器打开 [本地面板](http://127.0.0.1:28765/)。回到启动窗口，粘贴自己的 DeepSeek API Key，按回车。输入不会显示，密钥仅在本次进程中使用。也可以提前设置环境变量 AGENTCERT_DEMO_MODEL_KEY 或 LLM_API_KEY。
4. 在面板中选择员工、维度和深度，启动评测。默认模型 deepseek-v4-flash。实际评测会向模型服务发送任务及答案并消耗 API 额度，请使用演示数据。

以后双击 **Start-AgentCert.bat**。使用时保留启动窗口，按 Ctrl+C 可停止服务。若已有面板运行，启动器会打开已有实例。切换到其他版本前请先关闭旧窗口。

## 可以体验什么

| 数字员工 | 任务 |
| --- | --- |
| 市场调研专员 | 根据近 30 天订单数推荐优先试销款 |
| 门店补货分析专员 | 根据近 7 天缺货次数找出优先排查品类 |
| 客服质检专员 | 根据近 7 天超时工单数判断积压风险 |

默认覆盖 14 个行为因子和正常、扰动、对抗三种条件。报告显示 14×3 矩阵、六维图、评分理由和风险简报。五档分数为 0、25、50、75、100，证据不足的格子不参与均分。首次打开没有历史报告，评测成功后最近一轮结果保存在 outputs/agentcert-course-report.json。

## 安装细节与排错

- 推荐 Windows 10/11 x64。使用系统自带 curl.exe。若缺少 WinGet，请更新 Microsoft App Installer，或手动安装 Python 3.11（勾选添加至 PATH）和 .NET 10 SDK，重新打开安装脚本。无需 pip 或 Git。
- 安装程序下载 [OpenClaw.NET 源码](https://github.com/clawdotnet/openclaw.net/tree/963ad624def0558ea413fefbabd94991a4459857)，校验 SHA-256 后在 .runtime 内编译 Gateway。仅安装本演示所需网关，不安装桌面客户端。上游使用 MIT 许可证，许可文件保留在 .runtime/gateway/LICENSE。
- 为复现课堂环境，安装时将 AgentRuntime 默认迭代上限从 10 调到 60，指定 Pkcs 10.0.16，跳过上游 Dashboard 和 AOT。AgentCert 自带网页面板。员工工作区位于 course_demo/.employees。
- 网络超时请确认能访问 codeload.github.com 和 api.nuget.org 后重试。校验失败时请勿跳过校验。安装失败时保留窗口中的首条错误信息。
- 开发者可在命令提示符运行 Install-AgentCert.bat --install-only 只安装不启动。服务入口为 course_demo/server.py，案例见 course_demo/employee_catalog.py，量表见 agentcert_demo 和 course_demo/report-rubric.json。
