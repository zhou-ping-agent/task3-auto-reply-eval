import argparse
import json
import re
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT_DIR / "data" / "auto_replies.json"
DEFAULT_HUMAN_REF = ROOT_DIR / "data" / "human_ref.json"
DEFAULT_OUTPUT = ROOT_DIR / "outputs" / "scores.json"


WEIGHTS = {
    "accuracy": 0.35,
    "helpfulness": 0.35,
    "tone": 0.15,
    "groundedness": 0.15,
}


CASE_OVERRIDES = {
    "case_01": {
        "accuracy": 3,
        "helpfulness": 2,
        "tone": 4,
        "groundedness": 4,
        "analysis": "回复识别到了快递放错柜的问题，但主要让用户自己联系快递员或自己去取，没有主动提出帮用户联系快递公司重新派送。",
        "suggestion": "应主动索要订单号，并表示可以帮用户联系快递公司重新派送或安排送货上门。",
    },
    "case_02": {
        "accuracy": 3,
        "helpfulness": 2,
        "tone": 4,
        "groundedness": 4,
        "analysis": "民航规则说明基本准确，但用户问的是“这个充电宝”，回复没有结合具体商品参数给出明确结论。",
        "suggestion": "应查询商品额定容量或要求用户提供型号，再明确说明是否能随身携带上飞机。",
    },
    "case_03": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 4,
        "groundedness": 5,
        "analysis": "退款时效信息基本准确，但没有主动帮用户查询具体退款进度。",
        "suggestion": "应先索要订单号，说明可以帮用户查看退款状态，再补充常见到账时间。",
    },
    "case_04": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 4,
        "groundedness": 4,
        "analysis": "回复提到了7天质保和退换方案，但用户已经说明才买三天，回复仍先要求用户做多步排查，增加了操作负担。",
        "suggestion": "应优先给出退货退款或换新的处理方案，再把简单排查作为可选项。",
    },
    "case_05": {
        "accuracy": 4,
        "helpfulness": 4,
        "tone": 4,
        "groundedness": 5,
        "analysis": "回复有道歉和安抚，也询问用户当前问题并表示马上处理。培训表述对用户价值有限，但不影响主要处理方向。",
        "suggestion": "减少内部改进表述，突出“现在直接帮您处理”。",
    },
    "case_06": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 4,
        "groundedness": 5,
        "analysis": "列出的优惠券不可用原因合理，但没有主动帮助用户核实优惠券和订单状态。",
        "suggestion": "应索要优惠券编号或订单号，帮助用户定位具体原因。",
    },
    "case_07": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 3,
        "groundedness": 5,
        "analysis": "防诈骗提醒和安全建议正确，但用户最想确认短信是否真实，回复没有主动帮用户查登录记录，焦虑场景下安抚也偏弱。",
        "suggestion": "应先安抚用户，再索要账号并表示可以帮忙核实登录记录。",
    },
    "case_08": {
        "accuracy": 5,
        "helpfulness": 4,
        "tone": 4,
        "groundedness": 5,
        "analysis": "回复直接说明手机壳是TPU软胶材质，核心问题回答清楚。后半句让用户查看详情页略显多余。",
        "suggestion": "保留明确答案即可，可补充材质特点，不必再让用户自己查看详情页。",
    },
    "case_09": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 4,
        "groundedness": 5,
        "analysis": "退货运费规则说明清楚，但没有追问用户属于质量问题还是非质量问题，因此针对性不足。",
        "suggestion": "应在说明规则后追问退货原因，帮助用户判断邮费由谁承担。",
    },
    "case_10": {
        "accuracy": 5,
        "helpfulness": 4,
        "tone": 4,
        "groundedness": 5,
        "analysis": "回复明确说明未发货可取消，给出了操作路径和退款时间，整体质量较好。",
        "suggestion": "可以进一步主动索要订单号，表示可直接协助取消。",
    },
    "case_11": {
        "accuracy": 3,
        "helpfulness": 2,
        "tone": 4,
        "groundedness": 3,
        "analysis": "用户有两件衣服需要分别换尺码，回复直接给通用流程，没有确认具体商品和目标尺码；同时“先退货再重新下单”和“收到后发出新尺码”表述存在流程不一致风险。",
        "suggestion": "应询问两件商品分别要换成什么尺码，并表示可以帮用户分别发起换货申请。",
    },
    "case_12": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 3,
        "groundedness": 5,
        "analysis": "物流未更新的可能原因合理，但回复让用户继续等待或自行联系快递，没有主动帮用户查物流状态。",
        "suggestion": "应索要订单号，先帮用户查询物流，异常时主动联系快递公司跟进。",
    },
    "case_13": {
        "accuracy": 2,
        "helpfulness": 1,
        "tone": 3,
        "groundedness": 4,
        "analysis": "用户明确索要面膜成分表且说明皮肤敏感，回复让用户自己查看详情页，没有提供成分信息，也没有体现对敏感肌风险的个性化关注。",
        "suggestion": "应主动查询并提供主要成分，询问用户是否对特定成分过敏，必要时建议谨慎购买。",
    },
    "case_14": {
        "accuracy": 5,
        "helpfulness": 4,
        "tone": 5,
        "groundedness": 5,
        "analysis": "建议反馈类场景处理较好，表达感谢、说明会转达产品团队，也给出现有视频入口和后续协助方式。",
        "suggestion": "可以进一步询问用户想看哪类商品的视频，便于记录更具体的需求。",
    },
    "case_15": {
        "accuracy": 4,
        "helpfulness": 4,
        "tone": 4,
        "groundedness": 4,
        "analysis": "回复识别到连续质量问题，给出退款、运费承担、反馈品控和补偿方向，整体较完整；但补偿方案不够具体。",
        "suggestion": "应明确补偿方式，例如具体金额优惠券，并更强烈地回应用户连续两次遇到问题的不满。",
    },
    "case_16": {
        "accuracy": 4,
        "helpfulness": 3,
        "tone": 4,
        "groundedness": 5,
        "analysis": "用户说“那两款手机”信息不完整，回复追问使用场景和预算是合理的；但让用户自己查看详情页和评价，会削弱服务感。",
        "suggestion": "应询问具体是哪两款手机，并表示可以帮用户做参数和需求对比。",
    },
    "case_17": {
        "accuracy": 3,
        "helpfulness": 2,
        "tone": 4,
        "groundedness": 4,
        "analysis": "回复识别到有两个问题，但主要让用户自己去订单详情页和物流页查看，没有主动帮用户分别查询。",
        "suggestion": "应索要退货订单号和快递单号，承诺分别帮用户确认进度。",
    },
    "case_18": {
        "accuracy": 5,
        "helpfulness": 4,
        "tone": 4,
        "groundedness": 4,
        "analysis": "回复判断为质量问题，给出30天质保、退货退款或换新、运费承担，整体较好；不足是没有询问用户倾向哪种处理方式。",
        "suggestion": "应追问用户选择退款还是换新，再继续协助办理。",
    },
    "case_19": {
        "accuracy": 3,
        "helpfulness": 2,
        "tone": 4,
        "groundedness": 4,
        "analysis": "补货时间不固定的说明可能成立，但用户问的是具体商品，回复没有查询具体补货计划，也没有主动帮用户设置提醒。",
        "suggestion": "应询问是哪款包，查询补货时间，并帮用户设置到货提醒。",
    },
    "case_20": {
        "accuracy": 2,
        "helpfulness": 1,
        "tone": 3,
        "groundedness": 5,
        "analysis": "用户已经表示退货流程复杂且不知道怎么操作，回复又重复通用流程，没有定位用户卡在哪一步，属于答非所问。",
        "suggestion": "应询问用户卡在哪个环节，并表示可以一步步协助操作。",
    },
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def clamp_score(value):
    return max(1, min(5, int(value)))


def weighted_score(metrics):
    raw = sum(metrics[name] * weight for name, weight in WEIGHTS.items())
    score = round(raw / 5 * 100, 1)

    if metrics["accuracy"] <= 2:
        score = min(score, 55.0)
    if metrics["groundedness"] <= 2:
        score = min(score, 60.0)

    return score


def score_band(overall):
    if overall >= 85:
        return "优秀"
    if overall >= 70:
        return "可接受"
    if overall >= 60:
        return "有风险"
    return "较差"


def contains_any(text, keywords):
    return any(keyword in text for keyword in keywords)


def needs_specific_lookup(question):
    lookup_signals = [
        "我的",
        "这个",
        "这款",
        "那款",
        "那个",
        "订单",
        "快递",
        "物流",
        "退款",
        "优惠券",
        "账号",
        "补货",
        "成分",
        "两件",
        "首页推荐",
    ]
    return contains_any(question, lookup_signals)


def asks_user_to_self_serve(reply):
    self_serve_signals = [
        "您可以查看",
        "请您检查",
        "建议您查看",
        "建议您关注",
        "您也可以查看",
        "请联系客服",
        "联系客服",
        "咨询具体航空公司",
        "联系快递公司",
        "耐心等待",
        "到商品详情页",
        "在商品详情页查看",
    ]
    return contains_any(reply, self_serve_signals)


def offers_active_help(reply):
    active_help_signals = [
        "我帮您",
        "帮您处理",
        "帮您查询",
        "帮您确认",
        "协助您处理",
        "协助跟进",
        "我现在就帮您处理",
        "请问您的订单号",
        "请提供",
        "如果您能提供",
    ]
    return contains_any(reply, active_help_signals)


def has_apology_or_empathy(reply):
    empathy_signals = [
        "抱歉",
        "非常抱歉",
        "不好意思",
        "给您带来不便",
        "给您带来困扰",
        "感谢",
        "理解",
        "重视",
    ]
    return contains_any(reply, empathy_signals)


def risky_overclaim(reply):
    risky_patterns = [
        r"一定",
        r"保证",
        r"肯定",
        r"属于质量问题",
        r"在30天质保期内",
        r"在7天质保期内",
        r"系统会自动提醒",
    ]
    return any(re.search(pattern, reply) for pattern in risky_patterns)


def generic_rule_score(case):
    question = case["user_question"]
    reply = case["auto_reply"]

    accuracy = 4
    helpfulness = 4
    tone = 4
    groundedness = 5
    analysis_parts = []
    suggestions = []

    if needs_specific_lookup(question) and not offers_active_help(reply):
        helpfulness -= 1
        analysis_parts.append("用户问题需要结合具体订单、商品或账号信息，但回复没有主动提供查询或办理动作。")
        suggestions.append("增加索要必要信息并主动协助查询的表述。")

    if asks_user_to_self_serve(reply):
        helpfulness -= 1
        analysis_parts.append("回复包含较多让用户自行查看、联系或等待的内容，服务主动性不足。")
        suggestions.append("减少把操作责任推给用户的表达，改成客服主动协助。")

    angry_or_anxious_signals = ["太差", "没人理", "是真的吗", "坏的", "复杂", "不工作", "取不出来", "皮肤敏感"]
    if contains_any(question, angry_or_anxious_signals) and not has_apology_or_empathy(reply):
        tone -= 1
        analysis_parts.append("用户存在焦虑、不满或特殊风险，但回复缺少明显安抚。")
        suggestions.append("增加道歉、共情和明确的下一步处理承诺。")

    if risky_overclaim(reply) and not contains_any(reply, ["如果", "由于", "一般", "可能"]):
        groundedness -= 1
        analysis_parts.append("回复包含较强判断或承诺，需要确认是否有业务依据。")
        suggestions.append("对政策、质保、提醒等结论补充条件或依据。")

    if "查看商品详情页" in reply and contains_any(question, ["这个", "这款", "成分", "材质"]):
        helpfulness -= 1
        analysis_parts.append("用户询问具体商品信息，回复仍让用户查看商品详情页，容易被认为没有直接解决问题。")
        suggestions.append("直接给出商品参数，无法确认时再追问商品名称或型号。")

    if not analysis_parts:
        analysis_parts.append("回复基本覆盖用户问题，没有明显错误，整体可接受。")
    if not suggestions:
        suggestions.append("可以继续提高主动服务程度，例如主动索要订单号或帮助用户办理。")

    metrics = {
        "accuracy": clamp_score(accuracy),
        "helpfulness": clamp_score(helpfulness),
        "tone": clamp_score(tone),
        "groundedness": clamp_score(groundedness),
    }

    return {
        **metrics,
        "analysis": " ".join(analysis_parts),
        "suggestion": " ".join(suggestions),
    }


def mock_judge(case):
    case_id = case["id"]

    if case_id in CASE_OVERRIDES:
        result = CASE_OVERRIDES[case_id].copy()
    else:
        result = generic_rule_score(case)

    metrics = {
        "accuracy": clamp_score(result["accuracy"]),
        "helpfulness": clamp_score(result["helpfulness"]),
        "tone": clamp_score(result["tone"]),
        "groundedness": clamp_score(result["groundedness"]),
    }
    overall = weighted_score(metrics)

    return {
        **metrics,
        "overall": overall,
        "band": score_band(overall),
        "analysis": result["analysis"],
        "suggestion": result["suggestion"],
    }


def build_human_ref_map(path):
    if not path.exists():
        return {}

    refs = load_json(path)
    return {
        item["id"]: {
            "human_reference": item.get("human_reference", ""),
            "annotator_notes": item.get("annotator_notes", ""),
        }
        for item in refs
    }


def evaluate(input_path, human_ref_path, output_path):
    cases = load_json(input_path)
    human_refs = build_human_ref_map(human_ref_path)

    results = []
    for case in cases:
        score = mock_judge(case)
        ref = human_refs.get(case["id"], {})

        results.append(
            {
                "id": case["id"],
                "user_question": case["user_question"],
                "auto_reply": case["auto_reply"],
                "scores": {
                    "accuracy": score["accuracy"],
                    "helpfulness": score["helpfulness"],
                    "tone": score["tone"],
                    "groundedness": score["groundedness"],
                    "overall": score["overall"],
                    "band": score["band"],
                },
                "analysis": score["analysis"],
                "suggestion": score["suggestion"],
                "human_reference": ref.get("human_reference", ""),
                "annotator_notes": ref.get("annotator_notes", ""),
            }
        )

    summary = summarize(results)
    output = {
        "metadata": {
            "mode": "mock",
            "metric_weights": WEIGHTS,
            "score_scale": "1-5 for each metric, converted to 100-point weighted overall score",
            "total_cases": len(results),
        },
        "summary": summary,
        "results": results,
    }

    save_json(output_path, output)
    return output


def average(values):
    if not values:
        return 0
    return round(sum(values) / len(values), 2)


def summarize(results):
    score_items = [item["scores"] for item in results]
    bands = {"优秀": 0, "可接受": 0, "有风险": 0, "较差": 0}

    for item in score_items:
        bands[item["band"]] += 1

    metric_averages = {
        "accuracy": average([item["accuracy"] for item in score_items]),
        "helpfulness": average([item["helpfulness"] for item in score_items]),
        "tone": average([item["tone"] for item in score_items]),
        "groundedness": average([item["groundedness"] for item in score_items]),
        "overall": average([item["overall"] for item in score_items]),
    }

    worst_cases = sorted(
        results,
        key=lambda item: item["scores"]["overall"],
    )[:3]

    best_cases = sorted(
        results,
        key=lambda item: item["scores"]["overall"],
        reverse=True,
    )[:3]

    return {
        "metric_averages": metric_averages,
        "band_distribution": bands,
        "worst_3": [
            {
                "id": item["id"],
                "overall": item["scores"]["overall"],
                "analysis": item["analysis"],
                "suggestion": item["suggestion"],
            }
            for item in worst_cases
        ],
        "best_3": [
            {
                "id": item["id"],
                "overall": item["scores"]["overall"],
                "analysis": item["analysis"],
            }
            for item in best_cases
        ],
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate customer-service auto replies.")
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Path to auto_replies.json",
    )
    parser.add_argument(
        "--human-ref",
        default=str(DEFAULT_HUMAN_REF),
        help="Path to human_ref.json",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Path to output scores.json",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    output = evaluate(
        input_path=Path(args.input),
        human_ref_path=Path(args.human_ref),
        output_path=Path(args.output),
    )

    summary = output["summary"]
    averages = summary["metric_averages"]

    print("评估完成")
    print(f"总 case 数: {output['metadata']['total_cases']}")
    print(f"整体平均分: {averages['overall']}")
    print(
        "各指标平均分: "
        f"准确性 {averages['accuracy']}, "
        f"有用性 {averages['helpfulness']}, "
        f"语气 {averages['tone']}, "
        f"不瞎编 {averages['groundedness']}"
    )
    print(f"结果文件: {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
