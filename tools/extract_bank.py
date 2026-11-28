#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把本地 CSV 题库与知识点分档表合成前端可用的 questions.json。"""
import csv, json, os, re, difflib

TIER_OF_TOPIC = {
    "RAG与检索": "y", "Agent与智能体": "y", "张量与计算图": "g", "模型压缩与优化": "g",
    "智算与算力形态": "g", "芯片与算力": "g", "框架与工具": "g", "华为云与生态": "g",
    "大模型技术": "g", "深度学习基础": "y", "机器学习基础": "y", "知识图谱与多模态": "y",
    "数据与处理": "y", "评估与指标": "g", "视觉与图像": "r", "语音与文本": "r",
    "行业场景": "r", "开发流程与部署": "g", "基础概念与生态": "r", "其他杂题": "r",
}

KEYWORDS = {
    "RAG与检索": ["RAG", "检索增强", "向量数据库", "Embedding", "向量", "召回", "重排", "知识库", "Chroma", "FAISS", "切片", "chunk"],
    "Agent与智能体": ["Agent", "智能体", "工具调用", "规划", "ReAct", "记忆", "多智能体", "MCP", "自主"],
    "张量与计算图": ["张量", "Tensor", "计算图", "动态图", "静态图", "shape", "形状", "阶", "维度", "广播", "自动微分", "反向传播", "梯度"],
    "模型压缩与优化": ["量化", "剪枝", "蒸馏", "模型压缩", "低秩", "混合精度", "显存优化"],
    "智算与算力形态": ["智算", "算力", "NPU", "昇腾", "Atlas", "算力网络", "异构", "鲲鹏", "GPU", "TPU", "集群"],
    "芯片与算力": ["芯片", "达芬奇", "CANN", "昇腾", "GPU", "NPU", "制程", "带宽", "HBM", "算力单位", "TOPS", "FLOPS"],
    "框架与工具": ["MindSpore", "PyTorch", "TensorFlow", "PaddlePaddle", "Keras", "ModelArts", "框架", "nn.", "torch", "API"],
    "华为云与生态": ["华为云", "ModelArts", "OBS", "SFS", "SWR", "IMS", "ECS", "VPC", "CCE", "IAM", "云硬盘", "BMS"],
    "大模型技术": ["大模型", "LLM", "Transformer", "注意力", "微调", "SFT", "RLHF", "Prompt", "Token", "预训练", "上下文", "DeepSeek", "MoE"],
    "深度学习基础": ["卷积", "池化", "激活函数", "ReLU", "Softmax", "Dropout", "BatchNorm", "损失函数", "优化器", "学习率", "过拟合", "欠拟合", "正则化", "全连接"],
    "机器学习基础": ["监督学习", "无监督", "聚类", "分类", "回归", "决策树", "随机森林", "SVM", "K-means", "特征工程", "交叉验证", "偏差", "方差"],
    "知识图谱与多模态": ["知识图谱", "三元组", "实体", "关系抽取", "多模态", "图文", "跨模态"],
    "数据与处理": ["数据清洗", "标注", "数据增强", "采样", "不平衡", "数据集", "归一化", "特征选择"],
    "评估与指标": ["准确率", "召回率", "F1", "混淆矩阵", "AUC", "评估指标", "BLEU", "ROUGE", "精度"],
    "视觉与图像": ["图像", "视觉", "目标检测", "分割", "OCR", "人脸", "CNN", "ResNet"],
    "语音与文本": ["语音", "ASR", "TTS", "文本", "分词", "NLP", "自然语言", "情感分析"],
    "行业场景": ["行业", "医疗", "金融", "制造", "电力", "交通", "农业", "场景落地", "解决方案"],
    "开发流程与部署": ["部署", "推理", "服务化", "容器", "Kubernetes", "K8s", "Docker", "CI/CD", "流水线", "上线", "运维"],
    "基础概念与生态": ["人工智能", "AI", "机器学习", "深度学习", "算法", "模型", "训练", "推理", "数据"],
}

def classify(stem):
    best, score = "其他杂题", 0
    for topic, words in KEYWORDS.items():
        s = 0
        for w in words:
            if w.lower() in stem.lower():
                s += len(w) + 1
        if s > score:
            best, score = topic, s
    return best


SRC = r"C:\Users\35342\Doubao\chats\2026-11-27\new-chat-3\题库"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "questions.json")

BANK_SHORT = {
    "2026AI方向—HCIA-AI": ("hcia", "HCIA-AI 2026AI 方向"),
    "3+1 基于DeepSeek和RAG构建智能": ("rag", "3+1 RAG 与 DeepSeek"),
    "3+1 华为人工智能技术链与实践": ("chain", "3+1 技术链与实践"),
    "3+1  AIAgent技术与应用实践": ("agent", "3+1 AI Agent"),
    "3+1 AIAgent技术与应用实践": ("agent", "3+1 AI Agent"),
}

PUNCT = "[\s，。；：、？！（）()“”\"'‘’《》,.;:*·]"

def norm(s):
    return re.sub(PUNCT, "", s or "")


def parse_topics(path):
    """返回 {normalized_stem: (topic, tier)}"""
    tiers = {"必背": "g", "易混": "y", "靠常识": "r"}
    cur_tier, cur_topic, out = None, None, {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            m = re.match(r"^##\s+(必背|易混|靠常识)", line)
            if m:
                cur_tier = tiers[m.group(1)]
                continue
            m = re.match(r"^###\s+(.+?)（\d+\s*题）", line)
            if m:
                cur_topic = m.group(1).strip()
                continue
            m = re.match(r"^-\s+\[(.+?)\]\s+(.+?)\s*→\s*\*\*([A-D、]+)\*\*", line)
            if m and cur_tier:
                n = norm(m.group(2))
                out[n] = (cur_topic, cur_tier)
    return out


def split_options(raw):
    parts = [p.strip() for p in raw.split("|") if p.strip()]
    opts, letters = [], []
    for p in parts:
        m = re.match(r"^([A-D])[\.．、]\s*(.+)$", p)
        if m:
            letters.append(m.group(1))
            opts.append(m.group(2).strip())
        else:
            opts.append(p)
    return opts, letters


def main():
    topics = parse_topics(os.path.join(SRC, "知识点分档.md"))
    keys = list(topics.keys())

    def find_topic(stem):
        n = norm(stem)
        if n in topics:
            return topics[n]
        hit = difflib.get_close_matches(n, keys, n=1, cutoff=0.82)
        if hit:
            return topics[hit[0]]
        topic = classify(stem)
        return (topic, TIER_OF_TOPIC.get(topic, "r"))

    rows, missing_topic = [], 0
    with open(os.path.join(SRC, "题库_全量.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            bank = r["题库"].strip()
            key, name = BANK_SHORT.get(bank, ("other", bank))
            stem = r["题干"].strip()
            opts, letters = split_options(r["选项"])
            ans = [re.sub(r"[^A-D]", "", x) for x in re.split(r"[、,，/]", r["正确答案"]) if x.strip()]
            ans = [a for a in ans if a]
            top = find_topic(stem)
            if not top:
                missing_topic += 1
            rows.append({
                "id": int(r["题目ID"]),
                "b": key,
                "bn": name,
                "no": int(r["题号"]),
                "t": {"单选": "s", "多选": "m", "判断题": "j"}.get(r["题型"].strip(), "s"),
                "q": stem,
                "o": opts,
                "a": ans,
                "topic": top[0] if top else "",
                "tier": top[1] if top else "",
            })
    counters = {}
    for x in rows:
        k = x["b"]
        counters.setdefault(k, {"n": 0, "s": 0, "m": 0, "j": 0, "g": 0, "y": 0, "r": 0, "none": 0})
        c = counters[k]
        c["n"] += 1
        c[x["t"]] += 1
        c[x["tier"] or "none"] += 1
    data = {"generated": "2026-11-28", "count": len(rows), "banks": counters, "questions": rows}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("rows:", len(rows), "bytes:", os.path.getsize(OUT), "unmatched_topic:", missing_topic)
    print("counters:", json.dumps(counters, ensure_ascii=False))


if __name__ == "__main__":
    main()
