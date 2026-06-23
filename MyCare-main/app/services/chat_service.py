import json
import re
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import current_app

from app.repositories.conversation_repository import ConversationRepository
from app.repositories.knowledge_repository import KnowledgeRepository


DEFAULT_CONVERSATION_TITLE = "新的諮詢"
LONG_TERM_CARE_DISCLAIMER = (
    "提醒：MyCare 提供中華民國 116 年長照 3.0 資訊導引，不取代醫療診斷、"
    "照管中心評估或主管機關正式核定；緊急狀況請立即撥打 110、119，"
    "長照申請、資格、額度與地方資源請洽 1966 或所在地照管中心確認。"
)
OUT_OF_SCOPE_MESSAGE = (
    "我目前只能回答中華民國 116 年長照 3.0 相關諮詢。若你的問題和照護、"
    "申請、看護、陪伴、送餐、喘息、居家服務、交通接送、輔具、無障礙、"
    "失能資格、補助額度、照管中心或 1966 有關，請補充情境，我會接著協助整理。"
)
NEEDS_REVIEW_PREFIX = (
    "這類問題無法替代正式資格認定，也不能保證補助金額、長照等級或核定結果。"
    "我可以先協助整理官方資訊與可能方向，實際結果仍需由 1966、地方照管中心"
    "或主管機關依個案評估確認。"
)
EMERGENCY_MESSAGE = (
    "你提到的狀況可能需要立即協助。若有人身安全、急性醫療或受傷風險，"
    "請先撥打 119 或 110；若是急迫照護安排，也可同步聯繫 1966 或地方照管中心。"
)

IN_SCOPE_TERMS = (
    "長照",
    "長期照顧",
    "長期照護",
    "照護",
    "照顧",
    "申請",
    "申請資料",
    "應備文件",
    "所需文件",
    "準備資料",
    "文件",
    "資料",
    "資格",
    "補助",
    "額度",
    "失能",
    "失能等級",
    "長照等級",
    "長照需要等級",
    "分級標準",
    "評估標準",
    "照顧管理評估量表",
    "CMS",
    "失智",
    "看護",
    "陪伴",
    "送餐",
    "餐食",
    "共餐",
    "備餐",
    "居家",
    "喘息",
    "日照",
    "日間照顧",
    "家庭托顧",
    "小規模",
    "小規模多機能",
    "交通接送",
    "復能",
    "輔具",
    "輪椅",
    "助行器",
    "拐杖",
    "照顧床",
    "電動床",
    "氣墊床",
    "便盆椅",
    "沐浴椅",
    "移位機",
    "移位板",
    "助聽器",
    "安全看視",
    "無障礙",
    "照管",
    "照管中心",
    "1966",
    "服務",
    "機構",
    "機構資料",
    "行政區域",
    "縣市",
    "六都",
    "臺北市",
    "台北市",
    "新北市",
    "桃園市",
    "臺中市",
    "台中市",
    "臺南市",
    "台南市",
    "高雄市",
    "115",
    "116",
    "3.0",
    "3．0",
    "老人",
    "長輩",
    "家屬",
    "主要照顧者",
)
OUT_OF_SCOPE_TERMS = ("股票", "投資", "遊戲", "寫程式", "旅遊", "電影", "星座", "天氣")
EMERGENCY_TERMS = ("緊急", "昏倒", "呼吸困難", "胸痛", "自殺", "暴力", "受傷", "出血")
REVIEW_TERMS = (
    "資格",
    "符合",
    "核定",
    "補助多少",
    "補助額度",
    "給付",
    "一定可以",
    "保證",
    "通過",
    "失能等級",
    "長照等級",
    "自付",
)
SERVICE_KEYWORD_RULES = (
    (
        ("行動不便", "移動不便", "走路", "輪椅", "跌倒", "外出", "就醫", "復健"),
        (
            "居家服務",
            "交通接送",
            "輔具服務",
            "居家無障礙改善",
            "日間照顧",
            "喘息服務",
        ),
    ),
    (
        ("送餐", "餐食", "吃飯", "備餐", "營養", "吞嚥"),
        ("餐食照顧", "送餐或共餐資源", "營養照護", "居家服務"),
    ),
    (
        ("看護", "陪伴", "洗澡", "沐浴", "照顧", "照護", "居家"),
        ("居家服務", "日間照顧", "家庭托顧", "小規模多機能", "喘息服務"),
    ),
    (
        ("失智", "記憶", "走失", "認知"),
        ("日間照顧", "失智社區服務據點", "小規模多機能", "喘息服務"),
    ),
)
DEFAULT_SERVICE_KEYWORDS = (
    "居家服務",
    "日間照顧",
    "家庭托顧",
    "小規模多機能",
    "專業服務/復能",
    "交通接送",
    "輔具服務",
    "居家無障礙改善",
    "喘息服務",
    "餐食或送餐資源",
)
SERVICE_DETAIL_RESPONSES = {
    "居家服務": (
        "居家服務細項",
        (
            "1. 基本身體清潔。\n"
            "2. 日常照顧協助。\n"
            "3. 測量生命徵象。\n"
            "4. 餵食與餐食照顧。\n"
            "5. 協助沐浴與洗頭。\n"
            "6. 陪同外出或就醫。\n"
            "7. 到宅沐浴車。"
        ),
    ),
    "日間照顧": (
        "日間照顧細項",
        (
            "1. 白天至日照中心接受照顧。\n"
            "2. 基本照顧與餐飲服務。\n"
            "3. 交通接送。\n"
            "4. 健康促進與文康休閒活動。\n"
            "5. 家屬指導與諮詢。"
        ),
    ),
    "家庭托顧": (
        "家庭托顧",
        "目前知識庫明列家庭托顧屬於照顧服務項目，但沒有提供更細的服務內容說明。",
    ),
    "小規模多機能": (
        "小規模多機能",
        (
            "1. 以日間照顧為基礎提供照顧。\n"
            "2. 可依需求提供臨時夜間住宿。\n"
            "3. 實際使用方式需依個案需求、照顧計畫與地方資源安排。"
        ),
    ),
    "喘息服務": (
        "喘息服務細項",
        (
            "1. 居家喘息：照顧服務員到宅接手短時間照顧。\n"
            "2. 機構喘息：個案至住宿式長照機構短暫停留，接受 24 小時照顧。\n"
            "3. 社區喘息：可於日間照顧中心、巷弄長照站或夜間小規模多機能服務中心接受照顧。"
        ),
    ),
    "交通接送": (
        "交通接送細項",
        (
            "1. 社區式服務交通接送。\n"
            "2. 就醫交通接送。\n"
            "3. 復健交通接送。\n"
            "4. 實際額度與可服務路線需依所在地規定確認。"
        ),
    ),
    "輔具服務": (
        "輔具與居家無障礙細項",
        (
            "1. 輔具租借或購買。\n"
            "2. 居家扶手、門檻改善與環境安全調整。\n"
            "3. 移位、移動、沐浴排泄、居家照顧床、安全看視等智慧科技輔具。"
        ),
    ),
    "專業服務": (
        "專業服務細項",
        (
            "1. IADLs/ADLs 復能照護。\n"
            "2. 營養照護。\n"
            "3. 進食與吞嚥照護。\n"
            "4. 困擾行為照護。\n"
            "5. 臥床或長期活動受限照護。\n"
            "6. 居家環境安全或無障礙空間規劃指導。\n"
            "7. 居家護理指導與諮詢。"
        ),
    ),
}
SERVICE_DETAIL_TERMS = {
    "居家服務": ("居家服務",),
    "日間照顧": ("日間照顧", "日照"),
    "家庭托顧": ("家庭托顧",),
    "小規模多機能": ("小規模多機能", "小規模"),
    "喘息服務": ("喘息", "喘息服務"),
    "交通接送": ("交通接送", "交通", "接送"),
    "輔具服務": ("輔具", "無障礙"),
    "專業服務": ("專業服務", "復能"),
}
OFFICIAL_LTC_MAP_URL = "https://ltcpap.mohw.gov.tw/public/index.html"
SIX_MUNICIPALITY_INSTITUTIONS = {
    "臺北市": [
        ("臺北市政府社會局委託財團法人伊甸社會福利基金會經營管理民生身障社區長照機構（日間照顧）", "臺北市松山民生東路五段163之1號", "02-27609605"),
        ("臺北市政府社會局委託財團法人喜憨兒社會福利基金會經營管理中山身障社區長照機構（日間照顧）", "臺北市長安西路5巷2號4樓", "02-25211032"),
        ("財團法人伊甸社會福利基金會附設臺北市私立台北居家式服務類長期照顧服務機構", "臺北市裕民六路120號", "02-28210320#103"),
        ("財團法人弘道老人福利基金會附設臺北市私立弘道居家式服務類長期照顧服務機構", "臺北市復興北路451號", "02-66131314"),
        ("財團法人老五老基金會附設臺北市私立老五老居家式服務類長期照顧服務機構", "臺北市石牌路1段14號3樓", "02-28929702"),
    ],
    "新北市": [
        ("財團法人天下為公社會福利慈善事業基金會附設新北市私立天下為公居家式服務類長期照顧服務機構", "新北市大同路三段423號1樓", "02-86488388"),
        ("社團法人愛福家協會附設新北市私立愛福家居家式服務類長期照顧服務機構", "新北市民權路7號4樓(A室)", "02-22500177"),
        ("新北市私立旺福居家長照機構", "新北市福隆路48號1樓", "02-28571526"),
        ("新北市私立全曜居家式服務類長期照顧服務機構", "新北市長元街100之2號1、2樓", "02-29722060"),
        ("財團法人台灣省私立健順養護中心附設新北市私立健順居家式服務類長期照顧服務機構", "新北市大勇街96號2樓", "89423255-10"),
    ],
    "桃園市": [
        ("錸工場股份有限公司附設桃園市私立錸工場社區長照機構", "桃園市019鄰華亞二路222號", "03-3280728"),
        ("桃園市私立旭登居家式服務類長期照顧服務機構", "桃園市樹仁三街601號3樓", "03-2181190"),
        ("桃園市私立聯新居家式服務類長期照顧服務機構", "桃園市廣泰路77號", "03-4941234"),
        ("桃園市私立家慈居家長照機構(八德元福)", "桃園市長興二路56號", "03-3909835"),
        ("桃園市私立慈照居家式服務類長期照顧服務機構", "桃園市中山東路21號4樓B2室", "03-3391181"),
    ],
    "臺中市": [
        ("臺中市私立博愛居家長照機構", "臺中市017鄰大智街129巷16弄8號1樓", "0916-096168"),
        ("祐瑞長期照顧服務有限公司附設臺中市私立祐瑞居家式服務類長期照顧服務機構", "臺中市松義街51巷16號1樓及夾層", "0955-852891"),
        ("臺中市私立金田居家長照機構", "臺中市011鄰忠孝街102號2、3樓", "04-26810820"),
        ("美家人力資源股份有限公司附設私立樂齡居家長照機構", "臺中市004鄰三賢街152號2樓、154號2樓(A室)", "04-35077388#302"),
        ("財團法人臺中市私立童庭社會福利慈善事業基金會附設臺中市私立童庭居家式服務類長期照顧服務機構", "臺中市長春街373巷52號2樓", "04-23360996"),
    ],
    "臺南市": [
        ("財團法人台南市基督教青年會社會福利慈善事業基金會附設臺南市私立YMCA居家式服務類長期照顧服務機構", "臺南市大同路一段59號5樓", "06-2143510"),
        ("財團法人台南市基督教青年會社會福利慈善事業基金會附設臺南市私立東門社區式服務類長期照顧服務機構", "臺南市大同路一段59號2樓、3樓", "06-2159728"),
        ("高雄榮民總醫院臺南分院附設樂活居家式服務類長期照顧服務機構", "臺南市復興路427號", "06-3125101"),
        ("奇美醫療財團法人附設臺南市私立奇美綜合長照機構", "臺南市國華街110號2樓", "06-2829106"),
        ("奇美醫療財團法人附設臺南市私立柳營奇美綜合長照機構", "臺南市17鄰營前街16號1樓", "06-6226999"),
    ],
    "高雄市": [
        ("衛生福利部旗山醫院居家式服務類長期照顧服務機構", "高雄市東新街25巷8號5樓", "07-6613811#3609"),
        ("高雄市同愛社會福利關懷協會附設高雄市私立同愛居家式服務類長期照顧服務機構", "高雄市復橫一路242號2樓", "07-2155211"),
        ("高雄市玉山社會福利關懷協會私立弘宥居家長照機構", "高雄市重愛路22巷48號", "07-3106023"),
        ("新高雄紅十字會附設私立紅十字居家長照機構", "高雄市維新路122號10樓", "07-7902007"),
        ("社團法人高雄市八方義行團關懷協會私立八方居家長照機構", "高雄市中山東路58巷32號", "07-7190805"),
    ],
}
CITY_ALIASES = {
    "台北市": "臺北市",
    "臺北市": "臺北市",
    "新北市": "新北市",
    "桃園市": "桃園市",
    "台中市": "臺中市",
    "臺中市": "臺中市",
    "台南市": "臺南市",
    "臺南市": "臺南市",
    "高雄市": "高雄市",
}


class OllamaChatClient:
    def __init__(self, base_url, model, timeout, temperature, top_p):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.temperature = temperature
        self.top_p = top_p

    def chat(self, messages):
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "top_p": self.top_p,
            },
        }
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Ollama 回應失敗：HTTP {exc.code} {detail}") from exc
        except URLError as exc:
            raise RuntimeError(f"無法連線到 Ollama：{exc.reason}") from exc
        except TimeoutError as exc:
            raise RuntimeError("Ollama 回應逾時") from exc

        content = (result.get("message") or {}).get("content", "").strip()
        if not content:
            raise RuntimeError("Ollama 未回傳可用內容")
        return content


class ChatService:
    def __init__(self, conversations=None, knowledge=None, ollama_client=None):
        self.conversations = conversations or ConversationRepository()
        self.knowledge = knowledge or KnowledgeRepository()
        self.ollama_client = ollama_client

    def answer(self, user_id, conversation_id, content):
        question = content.strip()
        if not question:
            raise ValueError("訊息內容不可為空")

        conversation = self.conversations.get_for_user(conversation_id, user_id)
        if not conversation:
            raise LookupError("找不到諮詢紀錄")

        self.conversations.add_message(conversation, "user", question, "submitted")

        if self._is_emergency(question):
            answer = f"{EMERGENCY_MESSAGE}\n\n{LONG_TERM_CARE_DISCLAIMER}"
            status = "needs_review"
            versions = []
        elif not self._is_long_term_care_scope(question):
            answer = OUT_OF_SCOPE_MESSAGE
            status = "out_of_scope"
            versions = []
        else:
            versions = self._select_versions(question, self.knowledge.list_current())
            answer = self._generate_answer(conversation, question, versions)
            if self._needs_review(question):
                answer = f"{NEEDS_REVIEW_PREFIX}\n\n{answer}"
                status = "needs_review"
            else:
                status = "answered"
        answer = _sanitize_assistant_output(answer)

        assistant = self.conversations.add_message(
            conversation,
            "assistant",
            answer,
            status,
            model_name=self._model_name(),
        )
        for version in versions:
            self.conversations.add_citation(assistant, version)

        conversation.response_status = status
        if conversation.title == DEFAULT_CONVERSATION_TITLE:
            conversation.title = question[:30]
        self.conversations.commit()
        return assistant

    def _generate_answer(self, conversation, question, versions):
        if _looks_like_assistive_benefit_question(question):
            return self._assistive_benefit_answer(question)
        if _looks_like_disability_level_standard_question(question):
            return self._disability_level_standard_answer()
        if _looks_like_application_documents_question(question):
            return self._application_documents_answer()
        if _looks_like_benefit_amount_question(question):
            return self._benefit_amount_answer()
        if _looks_like_institution_query(question):
            return self._institution_answer(question)
        service_key = _detect_service_detail_key(question)
        if service_key and _looks_like_application_question(question):
            return self._service_application_answer(service_key)
        if service_key and _looks_like_service_detail_question(question):
            return self._service_detail_answer(service_key)
        if _looks_like_policy_difference_question(question):
            return self._policy_difference_answer()
        if _looks_like_policy_summary_question(question):
            return self._policy_summary_answer()
        if versions and _looks_like_service_catalog_question(question):
            return self._service_keyword_answer(question)

        if not versions or current_app.config.get("CHAT_PROVIDER") == "local":
            return self._local_answer(question, versions)

        messages = self._build_ollama_messages(conversation, question, versions)
        try:
            content = self._client().chat(messages)
        except RuntimeError:
            current_app.logger.exception("Ollama chat failed")
            return self._local_answer(question, versions)

        if "提醒：" not in content:
            content = f"{content.rstrip()}\n\n{LONG_TERM_CARE_DISCLAIMER}"
        return _sanitize_assistant_output(content)

    def _client(self):
        if self.ollama_client:
            return self.ollama_client
        return OllamaChatClient(
            base_url=current_app.config["OLLAMA_BASE_URL"],
            model=current_app.config["OLLAMA_MODEL"],
            timeout=current_app.config["OLLAMA_TIMEOUT_SECONDS"],
            temperature=current_app.config["CHAT_TEMPERATURE"],
            top_p=current_app.config["CHAT_TOP_P"],
        )

    def _build_ollama_messages(self, conversation, question, versions):
        system_prompt = (
            "你是 MyCare 長照 3.0 諮詢助理，只能回答中華民國 116 年長照 3.0 "
            "相關資訊。長照 3.0 資訊以衛福部長照專區、1966 長照專區、長照十年計畫 "
            "3.0（115-124 年）核定本與主管機關公告為主要依據。只要問題與照護、申請、"
            "看護、陪伴、送餐、喘息、居家服務、交通接送、輔具、無障礙、失能資格、"
            "分級補助額度、照管中心或 1966 有關，都視為長照諮詢範圍。請優先且明確依據"
            "下方「知識庫資料」回答，不要只用模型常識自由發揮。若知識庫資料不足，"
            "或官方資料沒有明確說明使用者問題，請直接說目前找不到相關官方資料，"
            "並建議洽 1966 或地方照管中心確認。不要把整份文件或關鍵詞貼給使用者；"
            "不要逐字貼上知識庫原文摘要；請改用自己的話整理成條列重點，只摘要和問題直接相關的細項。使用繁體中文，答案要務實、"
            "溫和、分點清楚。若使用者只問「可以申請哪些服務、有哪些服務、服務項目」，"
            "只依問題關鍵字列出服務名稱，不摘要知識庫長文，答案控制在 5 點內。不得編造"
            "正式核定結果。每次回答最後都要包含 MyCare 資訊導引提醒。"
        )
        knowledge_context = self._knowledge_context(versions)
        messages = [{"role": "system", "content": f"{system_prompt}\n\n{knowledge_context}"}]

        limit = current_app.config["CHAT_CONTEXT_MESSAGE_LIMIT"]
        history = list(conversation.messages)[-limit:]
        for item in history:
            if item.role in {"user", "assistant"}:
                messages.append({"role": item.role, "content": item.content})
        if not history or history[-1].role != "user" or history[-1].content != question:
            messages.append({"role": "user", "content": question})
        return messages

    def _knowledge_context(self, versions):
        if not versions:
            return "知識庫資料：目前沒有命中的本機知識庫條目。"
        lines = ["知識庫資料："]
        for index, version in enumerate(versions, start=1):
            lines.append(
                f"[{index}] 主題：{version.article.topic.name}\n"
                f"標題：{version.article.title}\n"
                f"內容：{_clean_knowledge_content(version.content)}\n"
                f"來源：{version.source_name} {version.source_url}"
            )
        return "\n\n".join(lines)

    def _local_answer(self, question, versions):
        if versions:
            if _looks_like_assistive_benefit_question(question):
                return self._assistive_benefit_answer(question)
            if _looks_like_disability_level_standard_question(question):
                return self._disability_level_standard_answer()
            if _looks_like_application_documents_question(question):
                return self._application_documents_answer()
            if _looks_like_benefit_amount_question(question):
                return self._benefit_amount_answer()
            if _looks_like_institution_query(question):
                return self._institution_answer(question)
            service_key = _detect_service_detail_key(question)
            if service_key and _looks_like_application_question(question):
                return self._service_application_answer(service_key)
            if service_key and _looks_like_service_detail_question(question):
                return self._service_detail_answer(service_key)
            if _looks_like_policy_difference_question(question):
                return self._policy_difference_answer()
            if _looks_like_policy_summary_question(question):
                return self._policy_summary_answer()
            if _looks_like_service_catalog_question(question):
                return self._service_keyword_answer(question)
            if _looks_like_application_question(question):
                return self._application_answer()

            return self._topic_summary_answer(versions)
        return (
            "目前找不到相關官方資料\n\n"
            "我目前的知識庫沒有找到能明確回答這個問題的官方資料，因此不直接推測答案。\n\n"
            "建議下一步\n\n"
            "1. 撥打 1966 長照服務專線確認。\n"
            "2. 聯絡所在地長期照顧管理中心。\n"
            "3. 補充縣市、被照顧者狀況與想申請的服務，我可以再依知識庫協助比對。"
        )

    @staticmethod
    def _topic_summary_answer(versions):
        titles = _dedupe(version.article.title for version in versions)[:5]
        lines = ["我找到相關官方資料主題"]
        for index, title in enumerate(titles, start=1):
            lines.append(f"{index}. {title}")
        lines.extend(
            [
                "",
                "目前可先確認",
                "1. 這個問題和上列長照資料主題有關。",
                "2. 但目前系統沒有更精準的整理規則，為避免直接貼原始摘要，我不直接輸出整段文件。",
                "3. 你可以補充個案情境、所在地或想申請的服務，我會再依知識庫整理成條列重點。",
                "",
                "提醒",
                "若要申請或確認可用服務，建議撥打 1966 或聯絡所在地照管中心。",
            ]
        )
        return "\n".join(lines)

    @staticmethod
    def _assistive_benefit_answer(question):
        if _looks_like_home_accessibility_benefit_question(question) and not _looks_like_assistive_device_benefit_question(question):
            return ChatService._home_accessibility_benefit_answer()
        if _looks_like_assistive_device_benefit_question(question) and not _looks_like_home_accessibility_benefit_question(question):
            return ChatService._assistive_device_benefit_answer()
        return (
            "輔具補助\n\n"
            "1. 輔具租借：可依個案需要申請租借。\n"
            "2. 輔具購買：可依照管中心評估結果申請購買補助。\n"
            "3. 智慧科技輔具：可用於租賃移位、移動、沐浴排泄、居家照顧床、安全看視等項目。\n\n"
            "居家無障礙改善補助\n\n"
            "1. 可用於扶手、門檻改善、居家環境安全調整等。\n"
            "2. 是否可補助及施作內容，需由照管中心依住家環境與個案需求評估。\n\n"
            "補助額度\n\n"
            "1. 輔具服務與居家無障礙改善：每 3 年額度第一組 40,000 元、第二組 60,000 元。\n"
            "2. 智慧科技輔具：自 115 年 7 月 1 日起，每 3 年 60,000 元額度。\n\n"
            "提醒\n\n"
            "實際可申請項目、額度組別、租借或購買方式與核銷流程，仍需由 1966 或所在地照管中心依個案評估確認。"
        )

    @staticmethod
    def _assistive_device_benefit_answer():
        return (
            "輔具補助\n\n"
            "1. 輔具租借：可依個案需要申請租借。\n"
            "2. 輔具購買：可依照管中心評估結果申請購買補助。\n"
            "3. 常見相關項目：輪椅、助行器、拐杖、沐浴椅、便盆椅、照顧床、氣墊床、移位設備等，實際品項以評估與地方規定為準。\n"
            "4. 智慧科技輔具：可用於租賃移位、移動、沐浴排泄、居家照顧床、安全看視等項目。\n\n"
            "補助額度\n\n"
            "1. 輔具服務：每 3 年額度第一組 40,000 元、第二組 60,000 元。\n"
            "2. 智慧科技輔具：自 115 年 7 月 1 日起，每 3 年 60,000 元額度。\n\n"
            "提醒\n\n"
            "是否能購買或租借、可補助金額與核銷方式，需由 1966 或所在地照管中心依個案需求評估確認。"
        )

    @staticmethod
    def _home_accessibility_benefit_answer():
        return (
            "居家無障礙改善補助\n\n"
            "1. 可用於扶手、門檻改善、居家環境安全調整等。\n"
            "2. 會依個案身體狀況、居住環境與照顧需求評估可改善項目。\n"
            "3. 施作前建議先完成照管中心評估，避免自行施工後無法核銷。\n\n"
            "補助額度\n\n"
            "1. 居家無障礙改善：每 3 年額度第一組 40,000 元、第二組 60,000 元。\n"
            "2. 實際可用額度與自付比例，需依身分別、地方規定與評估結果確認。\n\n"
            "提醒\n\n"
            "若要申請或確認可改善項目，建議撥打 1966 或聯絡所在地照管中心。"
        )

    @staticmethod
    def _disability_level_standard_answer():
        return (
            "長照失能等級怎麼判定\n\n"
            "1. 長照需要等級不是由家屬或使用者自行對照判定。\n"
            "2. 申請後，會由各縣市長期照顧管理中心安排照管專員評估。\n"
            "3. 評估會使用官方「照顧管理評估量表」等工具，確認長照需要等級與給付額度。\n"
            "4. 符合長照需要等級第 2 級以上，且符合服務對象條件者，才可依照顧計畫使用長照服務。\n\n"
            "評估會看的方向\n\n"
            "1. 日常生活活動能力，例如進食、移位、走路、如廁、沐浴等。\n"
            "2. 工具性日常生活能力，例如外出、購物、備餐、用藥、家務等。\n"
            "3. 認知、情緒與行為狀況。\n"
            "4. 是否有特殊或複雜照護需求。\n"
            "5. 居家環境、家庭支持與主要照顧者負荷。\n\n"
            "目前無法提供自行判級\n\n"
            "官方公開資料沒有提供可讓一般民眾直接自行判定第幾級的完整簡易對照表；"
            "若你想確認個案屬於第幾級，請撥打 1966 或聯絡所在地照管中心安排正式評估。"
        )

    @staticmethod
    def _application_documents_answer():
        return (
            "申請長照建議先準備資料\n\n"
            "1. 被照顧者身分證明資料。\n"
            "2. 身心障礙證明或手冊（如有）。\n"
            "3. 失智症診斷證明或相關醫療報告（如有）。\n"
            "4. 被照顧者目前居住地址。\n"
            "5. 主要聯絡人姓名與電話。\n"
            "6. 目前照顧狀況，例如行動、進食、沐浴、如廁、就醫或照顧者負荷。\n\n"
            "官方資料提醒\n\n"
            "衛福部長照專區的全國申請頁主要說明申請管道與到府評估流程，"
            "未明列全國一致的完整應備文件清單；地方政府申辦頁可能另有規定。"
            "例如地方申辦頁可能要求身分證或身心障礙手冊。\n\n"
            "建議下一步\n\n"
            "撥打 1966 或聯絡所在地長期照顧管理中心，確認你所在地實際需要補交哪些文件。"
        )

    @staticmethod
    def _benefit_amount_answer():
        return (
            "照顧及專業服務每月給付額度\n\n"
            "1. 第 2 級：10,020 元。\n"
            "2. 第 3 級：15,460 元。\n"
            "3. 第 4 級：18,580 元。\n"
            "4. 第 5 級：24,100 元。\n"
            "5. 第 6 級：28,070 元。\n"
            "6. 第 7 級：32,090 元。\n"
            "7. 第 8 級：36,180 元。\n\n"
            "其他常見給付\n\n"
            "1. 交通接送：每月依居住地分區約 1,680、1,840、2,000 或 2,400 元。\n"
            "2. 輔具服務與居家無障礙改善：每 3 年額度第一組 40,000 元、第二組 60,000 元。\n"
            "3. 喘息服務：年度額度依等級提供，低中度約 32,340 元，重度等級可至 48,510 元。\n\n"
            "提醒\n\n"
            "實際核定額度、自付比例與可用服務，仍需由 1966 或所在地照管中心依個案評估確認。"
        )

    @staticmethod
    def _institution_answer(question):
        city = _detect_city(question)
        if city in SIX_MUNICIPALITY_INSTITUTIONS:
            rows = SIX_MUNICIPALITY_INSTITUTIONS[city][:5]
            lines = [f"{city}長照機構資料"]
            for index, (name, address, phone) in enumerate(rows, start=1):
                lines.append(
                    f"\n{index}. {name}\n"
                    f"機構地址：{address}\n"
                    f"連絡電話：{phone}"
                )
            lines.append(
                "\n提醒\n\n"
                "以上先列 5 筆，資料來源為衛福部長照服務資源地理地圖。"
                "機構服務狀態可能異動，建議聯繫前再至官方平台確認。"
            )
            return "\n".join(lines)

        city_label = city or "該縣市"
        return (
            f"{city_label}機構查詢\n\n"
            "目前本機知識庫先收錄六都的長照機構摘要資料；其他縣市建議至官方平台查詢最新名單。\n\n"
            "官方平台\n\n"
            f"{OFFICIAL_LTC_MAP_URL}\n\n"
            "查詢方式\n\n"
            "1. 選擇行政區定位或輸入地址。\n"
            "2. 選擇長照機構或需要的服務類型。\n"
            "3. 點選地圖上的機構查看名稱、地址與電話。"
        )

    @staticmethod
    def _service_keyword_answer(question):
        question = _normalize_text(question)
        services = []
        for terms, candidates in SERVICE_KEYWORD_RULES:
            if any(term in question for term in terms):
                services.extend(candidates)

        if not services:
            services = list(DEFAULT_SERVICE_KEYWORDS)

        services = _dedupe(services)[:8]
        service_lines = "\n".join(
            f"{index}. {service}" for index, service in enumerate(services, start=1)
        )
        return (
            "可申請服務\n\n"
            f"{service_lines}\n\n"
            "實際可申請項目仍需由 1966 或所在地照管中心依個案評估。"
        )

    @staticmethod
    def _service_detail_answer(service_key):
        heading, body = SERVICE_DETAIL_RESPONSES[service_key]
        return (
            f"{heading}\n\n"
            f"{body}\n\n"
            "提醒\n\n"
            "以上是目前知識庫有明確整理的內容；實際可使用項目仍需由 1966 或所在地照管中心依個案評估。"
        )

    @staticmethod
    def _policy_difference_answer():
        return (
            "長照 3.0 與原本服務的主要差異\n\n"
            "1. 更強調在地安老與連續照顧，讓長輩盡量在熟悉社區中獲得支持。\n"
            "2. 強化醫療與長照銜接，讓出院、復能、居家照顧之間的轉接更順。\n"
            "3. 擴大與細緻化服務對象，並加強中重度失能者照顧。\n"
            "4. 強化家庭支持，讓主要照顧者能取得喘息與照顧資源。\n"
            "5. 納入智慧照顧與居家安全概念，協助提升照顧效率與安全。\n\n"
            "簡單說\n\n"
            "長照 3.0 不是把原本服務推翻，而是在長照 2.0 的基礎上，強化社區、醫療銜接、"
            "家庭支持與中重度照顧。實際可用服務仍需由 1966 或所在地照管中心依個案評估。"
        )

    @staticmethod
    def _policy_summary_answer():
        return (
            "長照 3.0 重點摘要\n\n"
            "1. 115 年起實施，延續長照 2.0 的社區照顧基礎。\n"
            "2. 目標是讓照顧更連續，並強化健康老化、在地安老與安寧善終。\n"
            "3. 方向包含醫療長照銜接、擴大服務對象、中重度照顧、家庭支持、智慧照顧與機構量能。\n\n"
            "提醒\n\n"
            "若你想確認自己或家人可使用哪些服務，仍建議撥打 1966 或聯絡所在地照管中心評估。"
        )

    @staticmethod
    def _service_application_answer(service_key):
        heading, _body = SERVICE_DETAIL_RESPONSES[service_key]
        return (
            f"{heading}申請說明\n\n"
            f"目前知識庫沒有找到「{service_key}」單獨申請流程的明確官方資料。\n\n"
            "可先依長照服務申請方式辦理\n\n"
            "1. 撥打 1966 長照服務專線。\n"
            "2. 聯絡所在地長期照顧管理中心。\n"
            "3. 使用衛福部線上申請。\n"
            "4. 若正在住院，可洽出院準備銜接長照服務團隊協助提出。\n\n"
            "提醒\n\n"
            "是否可使用該服務，仍需由照管中心依個案需求、照顧計畫與地方資源評估。"
        )

    @staticmethod
    def _application_answer():
        return (
            "長照服務申請方式\n\n"
            "1. 撥打 1966 長照服務專線。\n"
            "2. 聯絡所在地長期照顧管理中心。\n"
            "3. 使用衛福部線上申請。\n"
            "4. 若正在住院，可洽出院準備銜接長照服務團隊協助提出。\n\n"
            "申請後流程\n\n"
            "1. 照管中心會安排評估。\n"
            "2. 符合長照需要等級第 2 級以上者，可依照顧計畫使用服務。\n"
            "3. 可使用的服務項目、額度與自付比例，會依個案狀況與地方資源核定。\n\n"
            "提醒\n\n"
            "正式資格、長照等級與服務組合，仍需由 1966 或所在地照管中心確認。"
        )

    def _model_name(self):
        if current_app.config.get("CHAT_PROVIDER") == "local":
            return "mycare-local-fallback-v1"
        return current_app.config["OLLAMA_MODEL"]

    @staticmethod
    def _is_emergency(question):
        question = _normalize_text(question)
        return any(term in question for term in EMERGENCY_TERMS)

    @staticmethod
    def _is_long_term_care_scope(question):
        question = _normalize_text(question)
        if any(term in question for term in OUT_OF_SCOPE_TERMS):
            return False
        return any(term in question for term in IN_SCOPE_TERMS)

    @staticmethod
    def _needs_review(question):
        question = _normalize_text(question)
        return any(term in question for term in REVIEW_TERMS)

    @staticmethod
    def _select_versions(question, versions):
        if not versions:
            return []
        question = _normalize_text(question)
        service_slugs = (
            "care-services",
            "professional-services",
            "respite-services",
            "assistive-home-accessibility",
            "transport-services",
            "meal-nutrition-services",
        )
        topic_map = {
            "policy-115-approved": ("115", "116", "3.0", "核定本", "政策", "計畫", "長照十年"),
            "application-eligibility": ("申請", "資格", "失能標準", "失能資格", "長照等級", "PAC", "失智"),
            "application-documents": ("申請資料", "準備資料", "應備文件", "所需文件", "文件", "身分證", "身心障礙手冊"),
            "care-need-level-assessment": ("失能等級", "長照等級", "長照需要等級", "分級標準", "評估標準", "CMS", "照顧管理評估量表"),
            "benefit-levels": ("額度", "補助", "給付", "自付", "部分負擔", "第2級", "第8級", "分級"),
            "care-services": ("照顧服務", "居家", "日照", "日間照顧", "家庭托顧", "小規模", "看護", "陪伴", "沐浴"),
            "professional-services": ("專業服務", "復能", "營養照護", "吞嚥", "護理", "物理治療", "職能治療"),
            "respite-services": ("喘息", "照顧者休息", "居家喘息", "機構喘息", "社區喘息"),
            "assistive-home-accessibility": (
                "輔具", "輪椅", "助行器", "拐杖", "照顧床", "電動床", "氣墊床",
                "便盆椅", "沐浴椅", "移位機", "移位板", "助聽器", "無障礙",
                "扶手", "門檻", "智慧科技", "安全看視"
            ),
            "assistive-home-accessibility-benefit": (
                "輔具補助", "購買輔具", "租借輔具", "輪椅補助", "購買輪椅",
                "助行器補助", "拐杖補助", "照顧床補助", "電動床補助",
                "氣墊床補助", "便盆椅補助", "沐浴椅補助", "移位機補助",
                "居家無障礙補助", "無障礙空間補助", "居家改善"
            ),
            "transport-services": ("交通", "接送", "復健交通", "就醫交通", "BD03", "DA01"),
            "meal-nutrition-services": ("送餐", "餐食", "營養餐飲", "共餐", "備餐", "餵食"),
            "foreign-caregiver-families": ("外籍看護", "外看", "家庭看護", "照顧空窗"),
            "long-term-care-institutions": ("機構", "機構資料", "行政區域", "縣市", "六都"),
        }

        selected = []
        selected_ids = set()
        if _looks_like_service_catalog_question(question):
            for slug in service_slugs:
                for version in versions:
                    if version.article.topic.slug == slug and version.id not in selected_ids:
                        selected.append(version)
                        selected_ids.add(version.id)

        for slug, terms in topic_map.items():
            if any(term in question for term in terms):
                for version in versions:
                    if version.article.topic.slug == slug and version.id not in selected_ids:
                        selected.append(version)
                        selected_ids.add(version.id)

        max_items = current_app.config.get("CHAT_MAX_KNOWLEDGE_ITEMS", 6)
        return selected[:max_items]


def serialize_message(message):
    content = message.content
    if message.role == "assistant":
        content = _sanitize_assistant_output(content)
    citations = [
        {
            "title": citation.source_title,
            "url": citation.source_url,
            "retrievedAt": citation.retrieved_at.isoformat(),
        }
        for citation in message.citations
    ]
    next_steps = []
    if "1966" in content:
        next_steps.extend([
            {"type": "phone", "label": "撥打 1966", "target": "tel:1966"},
            {
                "type": "link",
                "label": "查看 1966 長照申請資訊",
                "target": "https://1966.gov.tw/LTC/cp-6533-70777-207.html",
            },
        ])
    if OFFICIAL_LTC_MAP_URL in content:
        next_steps.append(
            {
                "type": "link",
                "label": "開啟長照服務資源地圖",
                "target": OFFICIAL_LTC_MAP_URL,
            }
        )
    return {
        "id": message.id,
        "role": message.role,
        "content": content,
        "status": message.status,
        "modelName": message.model_name,
        "createdAt": message.created_at.isoformat(),
        "citations": citations,
        "nextSteps": next_steps,
    }


def serialize_conversation(conversation, include_messages=False):
    data = {
        "id": conversation.id,
        "title": conversation.title,
        "responseStatus": conversation.response_status,
        "createdAt": conversation.created_at.isoformat(),
        "updatedAt": conversation.updated_at.isoformat(),
    }
    if include_messages:
        data["messages"] = [
            serialize_message(message) for message in conversation.messages
        ]
    return data


def _normalize_text(value):
    return unicodedata.normalize("NFKC", value or "").strip()


def _looks_like_service_catalog_question(question):
    service_terms = ("項目", "有哪些", "哪些", "可申請", "可以申請", "能申請", "提供哪些")
    care_terms = (
        "長照",
        "照護",
        "照顧",
        "看護",
        "陪伴",
        "送餐",
        "喘息",
        "居家",
        "行動不便",
        "移動不便",
    )
    return any(term in question for term in service_terms) and any(
        term in question for term in care_terms
    )


def _looks_like_institution_query(question):
    question = _normalize_text(question)
    institution_terms = ("機構", "機構資料", "長照機構", "配合長照", "特約單位", "據點")
    query_terms = ("有哪些", "哪些", "查詢", "名單", "資料", "地址", "電話", "連絡電話")
    return any(term in question for term in institution_terms) and any(
        term in question for term in query_terms
    )


def _looks_like_benefit_amount_question(question):
    question = _normalize_text(question)
    amount_terms = ("補助金額", "補助額度", "補助多少", "給付額度", "能補助多少", "每月額度")
    level_terms = ("失能等級", "長照等級", "第2級", "第 2 級", "2級", "每個")
    return any(term in question for term in amount_terms) or (
        "補助" in question and any(term in question for term in level_terms)
    )


def _looks_like_assistive_benefit_question(question):
    question = _normalize_text(question)
    benefit_terms = ("補助", "額度", "購買", "租借", "申請", "多少")
    return (
        _looks_like_assistive_device_benefit_question(question)
        or _looks_like_home_accessibility_benefit_question(question)
    ) and any(
        term in question for term in benefit_terms
    )


def _looks_like_assistive_device_benefit_question(question):
    question = _normalize_text(question)
    assistive_terms = (
        "輔具",
        "智慧科技輔具",
        "輪椅",
        "助行器",
        "拐杖",
        "手杖",
        "四腳拐",
        "照顧床",
        "電動床",
        "病床",
        "氣墊床",
        "便盆椅",
        "沐浴椅",
        "洗澡椅",
        "移位機",
        "移位板",
        "移位帶",
        "爬梯機",
        "助聽器",
        "安全看視",
        "防壓瘡",
        "抽痰機",
        "氧氣機",
    )
    return any(term in question for term in assistive_terms)


def _looks_like_home_accessibility_benefit_question(question):
    question = _normalize_text(question)
    accessibility_terms = (
        "無障礙",
        "居家改善",
        "住宅改善",
        "環境改善",
        "空間改善",
        "扶手",
        "門檻",
        "斜坡",
        "坡道",
        "浴室改善",
        "廁所改善",
        "防滑",
    )
    return any(term in question for term in accessibility_terms)


def _looks_like_disability_level_standard_question(question):
    question = _normalize_text(question)
    level_terms = ("失能等級", "長照等級", "長照需要等級", "失能分級", "CMS")
    standard_terms = (
        "標準",
        "評估",
        "評斷",
        "判斷",
        "判定",
        "怎麼分",
        "如何分",
        "分級",
        "算幾級",
        "第幾級",
    )
    return any(term in question for term in level_terms) and any(
        term in question for term in standard_terms
    )


def _looks_like_application_documents_question(question):
    question = _normalize_text(question)
    application_terms = ("申請", "長照", "1966")
    document_terms = ("資料", "文件", "應備", "準備", "帶什麼", "身分證", "身心障礙手冊")
    return any(term in question for term in application_terms) and any(
        term in question for term in document_terms
    )


def _detect_city(question):
    question = _normalize_text(question)
    for alias, city in CITY_ALIASES.items():
        if alias in question:
            return city
    match = re.search(r"([\u4e00-\u9fff]{2,3}[縣市])", question)
    if match:
        return match.group(1)
    return None


def _looks_like_application_question(question):
    question = _normalize_text(question)
    application_terms = ("怎麼申請", "如何申請", "申請方式", "申請流程", "要怎麼申請", "如何辦理")
    return any(term in question for term in application_terms)


def _looks_like_service_detail_question(question):
    question = _normalize_text(question)
    detail_terms = ("有哪些", "哪些", "細項", "內容", "什麼是", "是什麼", "包含", "提供哪些")
    return any(term in question for term in detail_terms)


def _looks_like_policy_difference_question(question):
    question = _normalize_text(question)
    has_policy_term = any(term in question for term in ("長照3.0", "長照 3.0", "3.0", "3．0"))
    has_difference_term = any(term in question for term in ("差異", "差別", "不同", "原本", "2.0", "舊"))
    return has_policy_term and has_difference_term


def _looks_like_policy_summary_question(question):
    question = _normalize_text(question)
    has_policy_term = any(term in question for term in ("長照3.0", "長照 3.0", "核定本", "長照十年計畫", "115-124"))
    has_policy_intent = any(term in question for term in ("是什麼", "什麼是", "重點", "內容", "政策", "計畫", "說明"))
    return has_policy_term and has_policy_intent


def _detect_service_detail_key(question):
    question = _normalize_text(question)
    for service_key, terms in SERVICE_DETAIL_TERMS.items():
        if any(term in question for term in terms):
            return service_key
    return None


def _clean_knowledge_content(content):
    content = _normalize_text(content)
    content = _remove_keyword_lines(content)
    if "\n\n" in content and content.startswith("關鍵詞"):
        content = content.split("\n\n", 1)[1]
    return content


def _remove_keyword_lines(content, normalize=True):
    content = _normalize_text(content) if normalize else (content or "").strip()
    content = re.sub(r"(?m)^\s*關鍵詞\s*[:：].*(?:\n|$)", "", content)
    content = re.sub(r"回答長照\s*3\.0\s*政策問題時[，,].*?主要依據。?", "", content)
    content = re.sub(r"\n{3,}", "\n\n", content)
    return content.strip()


def _sanitize_assistant_output(content):
    content = _remove_keyword_lines(content, normalize=False)
    copied_starts = (
        "經評估為長照需要等級第 2 至第 8 級者",
        "輔具服務與居家無障礙環境改善可協助失能者取得",
        "衛福部長照專區公告《長照十年計畫",
        "長照服務可透過 1966 長照服務專線",
        "照顧服務包含居家服務、日間照顧、家庭托顧",
        "長照服務中的餐食相關需求可由多種服務連結",
    )
    for phrase in copied_starts:
        content = content.replace(phrase, "")
    content = _strip_markdown_markup(content)
    content = _convert_bullets_to_numbered_items(content)
    content = re.sub(r"\n{3,}", "\n\n", content)
    return content.strip()


def _strip_markdown_markup(content):
    lines = []
    for line in content.splitlines():
        line = re.sub(r"^\s{0,3}#{1,6}\s+", "", line)
        heading_match = re.match(r"^\s*\*\*([^*\n]+)\*\*\s*$", line)
        if heading_match:
            line = re.sub(r"[:：]\s*$", "", heading_match.group(1).strip())
        line = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", line)
        line = re.sub(r"__([^_\n]+)__", r"\1", line)
        lines.append(line)
    return "\n".join(lines)


def _convert_bullets_to_numbered_items(content):
    lines = []
    list_index = 1
    previous_was_item = False

    for raw_line in content.splitlines():
        match = re.match(r"^(\s*)[*\-•]\s+(.+)$", raw_line)
        if match:
            indent, text = match.groups()
            lines.append(f"{indent}{list_index}. {text.strip()}")
            list_index += 1
            previous_was_item = True
            continue

        if raw_line.strip():
            previous_was_item = bool(re.match(r"^\s*\d+\.\s+", raw_line))
            if not previous_was_item:
                list_index = 1
        elif not previous_was_item:
            list_index = 1
        lines.append(raw_line)

    return "\n".join(lines)


def _dedupe(values):
    result = []
    seen = set()
    for value in values:
        if value not in seen:
            result.append(value)
            seen.add(value)
    return result
