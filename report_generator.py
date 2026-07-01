import argparse
import json
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_SCORES = ROOT_DIR / "outputs" / "scores.json"
DEFAULT_OUTPUT = ROOT_DIR / "outputs" / "report.md"


METRIC_NAMES = {
    "accuracy": "准确性",
    "helpfulness": "有用性",
    "tone": "语气与安抚",
    "groundedness": "不瞎编/可依据性",
    "overall": "总分",
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(content)


def pct(count, total):
    if total == 0:
        return "0.0%"
    return f"{count / total * 100:.1f}%"


def metric_table(metric_averages):
    lines = [
        "| 指标 | 平均分 | 说明 |",
        "|---|---:|---|",
        f"| 准确性 | {metric_averages['accuracy']} / 5 | 是否回答用户核心问题，是否存在明显错误 |",
        f"| 有用性 | {metric_averages['helpfulness']} / 5 | 是否给出具体下一步，是否主动帮助用户处理 |",
        f"| 语气与安抚 | {metric_averages['tone']} / 5 | 是否礼貌、共情，是否照顾投诉或焦虑场景 |",
        f"| 不瞎编/可依据性 | {metric_averages['groundedness']} / 5 | 是否避免无依据承诺、错误政策和过度断言 |",
        f"| 总分 | {metric_averages['overall']} / 100 | 按权重换算后的整体质量分 |",
    ]
    return "\n".join(lines)


def distribution_table(distribution, total):
    order = ["优秀", "可接受", "有风险", "较差"]
    lines = [
        "| 分数段 | 数量 | 占比 | 解释 |",
        "|---|---:|---:|---|",
    ]
    explanations = {
        "优秀": "可以直接扩大使用",
        "可接受": "整体可用，但仍有优化空间",
        "有风险": "需要人工复核或限制覆盖场景",
        "较差": "不建议自动回复直接发送",
    }

    for band in order:
        count = distribution.get(band, 0)
        lines.append(f"| {band} | {count} | {pct(count, total)} | {explanations[band]} |")

    return "\n".join(lines)


def case_table(results):
    lines = [
        "| Case | 总分 | 分档 | 准确性 | 有用性 | 语气 | 不瞎编 | 主要问题 |",
        "|---|---:|---|---:|---:|---:|---:|---|",
    ]

    for item in results:
        scores = item["scores"]
        lines.append(
            f"| {item['id']} | {scores['overall']} | {scores['band']} | "
            f"{scores['accuracy']} | {scores['helpfulness']} | "
            f"{scores['tone']} | {scores['groundedness']} | {item['analysis']} |"
        )

    return "\n".join(lines)


def worst_case_section(worst_cases):
    lines = []

    for index, item in enumerate(worst_cases, start=1):
        lines.extend(
            [
                f"### {index}. {item['id']}：{item['overall']} 分",
                "",
                f"- 问题分析：{item['analysis']}",
                f"- 改进建议：{item['suggestion']}",
                "",
            ]
        )

    return "\n".join(lines).strip()


def best_case_section(best_cases):
    lines = []

    for index, item in enumerate(best_cases, start=1):
        lines.extend(
            [
                f"- {index}. {item['id']}：{item['overall']} 分。{item['analysis']}",
            ]
        )

    return "\n".join(lines)


def generate_report(data):
    metadata = data["metadata"]
    summary = data["summary"]
    averages = summary["metric_averages"]
    distribution = summary["band_distribution"]
    results = data["results"]
    total_cases = metadata["total_cases"]

    content = f"""# 客服自动回复质量评估报告

## 1. 评估结论

本次共评估 {total_cases} 条客服自动回复，整体平均分为 **{averages['overall']} / 100**。

整体来看，自动回复的基础礼貌度和事实安全性尚可，但主要短板是 **有用性不足**。很多回复能给出通用说明，却没有主动帮助用户查询订单、物流、商品参数或售后状态，容易出现“说得没错，但没真正帮用户解决问题”的情况。

## 2. 指标平均分

{metric_table(averages)}

本次评估中，有用性平均分最低，说明当前自动回复更偏向“知识说明”，还没有充分做到“客服协助”。

## 3. 分数段分布

{distribution_table(distribution, total_cases)}

## 4. 最差 3 条 Case

{worst_case_section(summary['worst_3'])}

## 5. 表现较好的 Case

{best_case_section(summary['best_3'])}

## 6. 全量评分明细

{case_table(results)}

## 7. 局限性讨论

1. 当前 mock 评分主要基于规则和人工参考标注总结，不能真正访问订单、商品、物流、优惠券、账号等业务系统。
2. 对“准确性”的判断依赖现有文本信息，如果回复中的政策、质保期、航司规定发生变化，规则评分可能无法及时发现。
3. 对语气的判断比较粗粒度，难以完全识别用户真实情绪，例如焦虑、讽刺、强烈不满等隐含表达。
4. 样本只有 20 条，覆盖场景有限，不能代表所有客服自动回复质量。
5. mock 规则可复现、稳定，但不如真实 LLM judge 灵活；真实 LLM judge 又可能存在评分波动，需要固定 prompt 并抽样人工复核。

## 8. 改进建议

1. 对需要查具体信息的场景，自动回复应优先索要订单号、商品名、账号或券编号，并承诺主动协助查询。
2. 对投诉、焦虑、安全风险、敏感肌等高风险场景，增加更强的安抚话术和人工接管策略。
3. 接入商品库、订单系统、物流系统和售后政策库，让自动回复能给出更具体、更有依据的答案。
4. 建立定期评估流水线，每周抽样评分，并跟踪准确性、有用性、语气、不瞎编四个指标趋势。
5. 对低于 60 分的回复进入人工复核，不建议直接自动发送给用户。

## 9. AI 工具使用情况

本项目使用 AI 工具辅助完成指标拆解、评分规则设计、代码生成和报告撰写。实际评分流程采用 mock judge 模式，不依赖真实 LLM API，因此可以稳定复现运行结果。
"""

    return content


def parse_args():
    parser = argparse.ArgumentParser(description="Generate markdown report from scores.json.")
    parser.add_argument(
        "--scores",
        default=str(DEFAULT_SCORES),
        help="Path to outputs/scores.json",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Path to generated report.md",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    data = load_json(Path(args.scores))
    report = generate_report(data)
    write_text(Path(args.output), report)

    print("报告生成完成")
    print(f"输入文件: {Path(args.scores).resolve()}")
    print(f"输出文件: {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
