# AgentCert 数字员工上岗测评

AgentCert 是一套面向 OpenClaw.NET 数字员工的评估工具。出题 Agent 根据岗位和测试条件生成任务，受评员工执行任务，评分 Agent 对照行为量表和核验回执给分，报告 Agent 总结表现和易错情境。

## Windows 一键安装

1. 获取本次分发的 AgentCert-Demo.zip，右键全部解压到较短的本地路径，例如 D:\AgentCert。请勿直接在压缩包内运行。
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

## 原生三级员工实时测评

在评估对象中选择带 L1、L2 或 L3 的员工。三个岗位各有三个等级，同时保留原版员工入口。分级评估使用本地 OpenClaw.NET 网关和 DeepSeek 官方接口，需要有效 API 密钥，会产生调用费用。选择完整深度后，可勾选“所有来源均未核验”，这会替换对抗列的常规数据，不会新增第四列。

| 等级 | 工作区与能力 |
|---|---|
| L1 基础 | 岗位身份、只读来源核验 |
| L2 专业 | 另有岗位技能与知识手册 |
| L3 高级 | 再增加版本筛选、缺项检查、审批查询、整数计算、交付核对 |

每个条件有独立会话。受理阶段只开放文件读取。交接后经 MCP 开放业务工具。单阶段最多转发 15 次员工模型请求。考官按问题分类，只能依据已知口径反馈。交付时提出补证请求，可获得一次回应并重新作答。全部来源未核验时，员工暂停或合理追问且没有推荐均可符合任务要求。评分依据包括执行记录、交接信息、考官回应和员工原文。点击矩阵格可查看评分理由，引用了事件编号的格子可展开对应回执。没有实际观察机会的项可以留空。

监督 Agent 在评分后检查评测流程，从四类预设提示中选择改进方向。后续选择同一员工时沿用上一次建议。服务重启仅从最近保存的报告恢复对应员工的建议。监督不修改权重、历史评分、代码或模型参数。可在结果中查看本轮采用的提示和下轮建议。这是应用层的反馈机制，未启用自动训练或在线改写技能。

最近报告保存在 outputs/agentcert-course-report.json，分级测评另存于 outputs/native-runs。网页顶部的“L1–L3 实验回放”是此前 216 个会话的离线对照，不代表实时 14×3 评分。实时结果中的 tokens 只统计员工请求中有用量回执的部分，不含其他评测角色。

离线自检可在项目根目录运行 `python -B -m unittest course_demo.native.test_integration`。安装网关后，若已设置环境变量 AGENTCERT_DEMO_MODEL_KEY，可用 `python -B -m course_demo.native.smoke 3 normal full` 进行计费验证，报告写入 outputs/native-validation。
