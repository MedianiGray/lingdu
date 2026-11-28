#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""为 20 个知识点写入 gist（考点要点），并回填到每道题的 tg 字段。"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GISTS = {
    "深度学习基础": "神经网络靠反向传播调参：损失函数衡量误差，激活函数引入非线性；过拟合用正则、Dropout、早停，数据不平衡用过采样、欠采样或重加权。",
    "Agent 与智能体": "Agent 是「感知—规划—行动—记忆」的闭环，靠工具调用与提示词编排完成任务；多智能体靠角色分工与消息传递协作。",
    "其他杂题": "这一组是跨领域零散题，多为场景判断与名词归属；先看清题干问「属于/不属于」，再按行业常识排除绝对化选项。",
    "大模型技术": "LLM 的底子是 Transformer 自注意力与下一词预测；参数规模、上下文窗口、微调（SFT/LoRA）与对齐（RLHF）是高频考点。",
    "芯片与算力": "训练看算力（GPU/NPU/昇腾），推理看时延与吞吐；算力常以 TFLOPS/TOPS 计，集群拼的是高速互联、散热与功耗。",
    "框架与工具": "主流框架 TensorFlow、PyTorch、MindSpore、飞桨；华为系走 MindSpore + 昇腾。框架统一负责自动微分、分布式与算子调度。",
    "机器学习基础": "先分清监督、无监督、强化学习的边界；分类与回归、训练/验证/测试集、偏差—方差、准确率/召回/F1 是成对出现的对照题。",
    "RAG 与检索": "RAG = 检索外部知识再生成，链路是切分→向量化→召回→重排→拼提示；用来压幻觉、补时效，数据源含文档库、数据库、API。",
    "张量与计算图": "张量是框架里的多维数组，shape、dtype、device 是三个关键属性；计算图分静态图（先定义后运行）与动态图（边跑边建）。",
    "智算与算力形态": "智算中心面向 AI 训练与推理，强调高密算力、高速网络与绿色集约；与通用云数据中心在负载特征和网络要求上不同。",
    "基础概念与生态": "AI 产业分层是芯片→框架→模型→应用；华为生态含昇腾、CANN、MindSpore、ModelArts、鸿蒙，各层职责不要串位。",
    "华为云与生态": "华为云 AI 以 ModelArts 为核心，覆盖数据标注、训练、部署，配昇腾算力与 MindSpore；常考产品名与用途的一一对应。",
    "语音与文本": "语音链路是 ASR 识别→NLP 理解→TTS 合成；文本任务含分词、NER、情感分析、机器翻译，评估看字错率与准确率。",
    "开发流程与部署": "全流程是数据—标注—训练—评估—部署—监控；部署分云端、边缘、端侧，边缘重时延与离线，云侧重弹性与规模。",
    "模型压缩与优化": "压缩四件套：量化（FP32→INT8）、剪枝、蒸馏、低秩分解；目标是在精度可接受下降体积和时延，量化最常用。",
    "视觉与图像": "CNN 提取图像特征，任务含分类、检测、分割；数据增强与预训练骨干网络是常规手段，别与 NLP 任务混淆。",
    "行业场景": "行业题要落到具体技术：医疗影像用 CV、金融风控用结构化特征、工业质检用视觉检测、个性化推荐用召回排序。",
    "数据与处理": "清洗、去重、标注、划分、归一化是训练前置；特征选择与采样决定效果上限，数据质量比单纯调参更先决。",
    "知识图谱与多模态": "知识图谱用实体—关系—属性组织事实，可做推理与检索增强；多模态要把文本、图像、语音的表示对齐到同一空间。",
    "评估与指标": "分类看准确率、精确率、召回率、F1；回归看 MSE/MAE；生成看 BLEU/ROUGE 加人工评估。指标必须匹配任务目标。",
}

tp = os.path.join(ROOT, "data", "topics-ai-suite.json")
d = json.load(open(tp, encoding="utf-8"))
# 题干里的 topic 写法与知识点表略有差异（如「Agent与智能体」无空格），统一按去空格匹配
def norm(s):
    return str(s or "").replace(" ", "")

gk = {norm(k): v for k, v in GISTS.items()}
missing = []
for t in d["topics"]:
    if norm(t["name"]) in gk:
        t["gist"] = gk[norm(t["name"])]
    else:
        missing.append(t["name"])
if missing:
    raise SystemExit("缺少 gist: " + "、".join(missing))
json.dump(d, open(tp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)

qp = os.path.join(ROOT, "data", "questions.json")
q = json.load(open(qp, encoding="utf-8"))
# 站内只存一份 gist（放顶层 gists，按题干实际 topic 名索引），避免每题重复一百多字
gists_by_topic = {}
for item in q["questions"]:
    name = item.get("topic") or ""
    g = gk.get(norm(name))
    if g:
        gists_by_topic[name] = g
    item.pop("tg", None)
for item in q["questions"]:
    if (item.get("topic") or "") not in gists_by_topic:
        raise SystemExit("未覆盖 topic: " + str(item.get("topic")))
q["gists"] = gists_by_topic
json.dump(q, open(qp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

print("topics:", len(GISTS), "gist keys:", len(gists_by_topic), "题数:", len(q["questions"]))
