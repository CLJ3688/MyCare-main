from datetime import date

from app.extensions import db
from app.models.entities import KnowledgeArticle, KnowledgeVersion, Topic
from app.repositories.knowledge_repository import KnowledgeRepository


DEFAULT_KNOWLEDGE = [
    {
        "slug": "policy-115-approved",
        "topic": "長照 3.0 核定本",
        "title": "長照十年計畫 3.0（115-124 年）核定本",
        "keywords": "115,116,長照3.0,長照十年計畫3.0,核定本,115-124年,行政院核定,政策總覽,健康老化,在地安老,安寧善終",
        "content": (
            "衛福部長照專區公告《長照十年計畫 3.0（115-124 年）核定本》，也就是"
            "《長期照顧十年計畫 3.0（115-124 年）》；行政院於"
            "中華民國 114 年 12 月 31 日核定，長照 3.0 自 115 年起正式實施。"
            "計畫願景為健康老化、在地安老、安寧善終，延續長照 2.0 的社區基礎、"
            "以人為本、連續照顧，並強化醫療與長照銜接。八大精進面向包含：營造共生社區、"
            "醫療長照無縫接軌、擴大服務對象、強化中重度照顧、提升機構量能、"
            "強化家庭支持、導入智慧照顧、落實安寧善終與人力專業發展。"
        ),
        "source_name": "衛福部長照專區：長照十年計畫 3.0",
        "source_url": "https://1966.gov.tw/LTC/cp-6572-85008-207.html",
    },
    {
        "slug": "application-eligibility",
        "topic": "申請資格與流程",
        "title": "長照服務申請資格與流程",
        "keywords": "申請,資格,失能資格,失能標準,長照等級,失能等級,2級,8級,1966,照管中心,線上申請,PAC,失智",
        "content": (
            "長照服務可透過 1966 長照服務專線、所在地長期照顧管理中心、衛福部線上申請，"
            "或住院期間洽出院準備銜接長照服務團隊提出。經各縣市長期照顧管理中心評估，"
            "符合長照需要等級第 2 級以上，且符合服務對象條件者，可依照顧計畫使用服務。"
            "服務對象包含 65 歲以上老人、55 歲以上原住民、失能身心障礙者、失智症者；"
            "自 115 年 1 月 1 日起，49 歲以下失智且失能者，以及急性後期整合照護計畫"
            "收案對象也納入長照給付對象。正式資格、長照等級與服務組合仍須由照管中心評估。"
        ),
        "source_name": "衛福部長照專區：申請長照服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6533-70777-207.html",
    },
    {
        "slug": "application-documents",
        "topic": "申請所需資料",
        "title": "長照服務申請建議準備資料",
        "keywords": "申請資料,應備文件,所需文件,準備資料,身分證,身心障礙手冊,身心障礙證明,健保卡,診斷證明,醫療報告,居住地址,聯絡電話",
        "content": (
            "衛福部長照專區的全國申請頁主要說明申請管道、到府評估、擬定照顧計畫與接受服務，"
            "未在該頁明列全國一致的完整應備文件清單。地方政府申辦頁可能另列應備文件，"
            "例如臺中市政府服務 e 櫃檯之長期照顧服務申請書頁面列出應備文件為身分證或身心障礙手冊。"
            "建議民眾申請或到府評估前，先備妥被照顧者身分證明資料、身心障礙證明或手冊（如有）、"
            "失智症診斷證明或其他醫療報告（如有）、居住地址與主要聯絡人電話。"
            "實際文件仍應以 1966、所在地長期照顧管理中心或地方線上申辦系統通知為準。"
        ),
        "source_name": "衛福部長照專區／臺中市政府服務 e 櫃檯",
        "source_url": "https://1966.gov.tw/LTC/cp-6533-70777-207.html",
    },
    {
        "slug": "care-need-level-assessment",
        "topic": "長照失能等級評估",
        "title": "長照需要等級評估方式與限制",
        "keywords": "失能等級,長照等級,長照需要等級,CMS,分級標準,評估標準,照顧管理評估量表,ADL,IADL,照管中心,1966",
        "content": (
            "衛福部長照專區申請頁說明，長照服務由各縣市長期照顧管理中心評估，"
            "確認長期照顧需要等級及長期照顧服務給付額度；符合長照需要等級第 2 級以上，"
            "並符合服務對象條件者，可依照顧計畫使用服務。衛福部另公告修訂"
            "「照顧管理評估量表」，作為照管專員評估長照需要的重要工具。"
            "官方公開資料未提供可由一般民眾自行直接判定第 2 至第 8 級的簡易對照表；"
            "實際等級仍須由照管中心依個案身心功能、日常生活活動、工具性日常生活活動、"
            "認知情緒行為、特殊照護需求、家庭支持與主要照顧者負荷等面向評估。"
        ),
        "source_name": "衛福部長照專區：申請長照服務／公告修訂照顧管理評估量表",
        "source_url": "https://1966.gov.tw/LTC/cp-6440-47563-207.html",
    },
    {
        "slug": "benefit-levels",
        "topic": "分級給付與補助額度",
        "title": "長照失能等級與給付額度",
        "keywords": "給付額度,補助額度,自付額,部分負擔,第一類,第二類,第三類,長照等級,失能等級,第2級,第8級,照顧及專業服務,交通接送,輔具,無障礙,喘息",
        "content": (
            "經評估為長照需要等級第 2 至第 8 級者，依照顧計畫提供四大給付："
            "照顧及專業服務、交通接送、輔具服務與居家無障礙改善、喘息服務。"
            "照顧及專業服務每月額度依等級為：第 2 級 10,020 元、第 3 級 15,460 元、"
            "第 4 級 18,580 元、第 5 級 24,100 元、第 6 級 28,070 元、"
            "第 7 級 32,090 元、第 8 級 36,180 元。交通接送每月依居住地分區為"
            "1,680、1,840、2,000 或 2,400 元。輔具服務與居家無障礙改善為每 3 年額度，"
            "第一組 40,000 元、第二組 60,000 元（115 年 7 月 1 日起實施）。"
            "喘息服務年度額度依等級提供，低中度約 32,340 元，重度等級可至 48,510 元。"
            "政府補助依經濟身分不同而有自付比例差異：第一類全額補助；第二類自付 5% 至 10%；"
            "第三類自付 16% 至 30%。實際核定額度與部分負擔請以照管中心評估與最新公告為準。"
        ),
        "source_name": "衛福部長照專區：申請長照服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6533-70777-207.html",
    },
    {
        "slug": "care-services",
        "topic": "照顧服務",
        "title": "照顧服務內容：居家、日照、家庭托顧與小規模多機能",
        "keywords": "照顧服務,居家服務,日間照顧,日照,家庭托顧,小規模多機能,看護,陪伴,沐浴,餵食,餐食照顧,陪同就醫,到宅沐浴車",
        "content": (
            "照顧服務包含居家服務、日間照顧、家庭托顧及小規模多機能等。居家服務由"
            "受訓照顧服務員到宅協助失能者，內容可包含基本身體清潔、日常照顧、測量生命徵象、"
            "餵食、餐食照顧、協助沐浴與洗頭、陪同外出或就醫、到宅沐浴車等。"
            "日間照顧讓失能或失智長輩白天至日照中心接受照顧，除基本照顧與餐飲服務外，"
            "也包含交通接送、健康促進、文康休閒、家屬指導與諮詢。小規模多機能除日照外，"
            "也可依需求提供臨時夜間住宿。使用哪些項目須依個案需求、照顧計畫與地方資源安排。"
        ),
        "source_name": "衛福部長照專區：照顧服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6451-69935-207.html",
    },
    {
        "slug": "professional-services",
        "topic": "專業服務",
        "title": "專業服務與復能照護",
        "keywords": "專業服務,復能,物理治療,職能治療,語言治療,護理,營養,心理,吞嚥,困擾行為,臥床,居家環境安全,無障礙規劃",
        "content": (
            "長照專業服務導入復能觀念，目標是指導個案與主要照顧者學習自主生活、照顧技巧，"
            "達成訓練目標後結案。同一專業服務目標原則上不超過 12 次、每週至多 1 次，"
            "並於 6 個月內完成。常見組合包含 IADLs/ADLs 復能照護、個別化服務計畫、"
            "營養照護、進食與吞嚥照護、困擾行為照護、臥床或長期活動受限照護、"
            "居家環境安全或無障礙空間規劃指導、居家護理指導與諮詢等。"
        ),
        "source_name": "衛福部長照專區：專業服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6451-70123-207.html",
    },
    {
        "slug": "respite-services",
        "topic": "喘息服務",
        "title": "喘息服務：居家、機構與社區喘息",
        "keywords": "喘息,喘息服務,主要照顧者,居家喘息,機構喘息,社區喘息,日照中心,巷弄長照站,小規模多機能,照顧者休息",
        "content": (
            "喘息服務協助主要照顧者暫時休息，並由合格服務人員或機構短時間接手照顧。"
            "居家喘息是照顧服務員到宅提供身體照顧，包含如廁、沐浴、穿換衣服、口腔清潔、"
            "進食、服藥、翻身、拍背、簡單被動式肢體關節活動、上下床、陪同運動等。"
            "機構喘息是個案至住宿式長照機構短暫停留，由機構提供 24 小時照顧。"
            "社區喘息可於日間照顧中心、巷弄長照站或夜間小規模多機能服務中心接受照顧。"
        ),
        "source_name": "衛福部長照專區：喘息服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6454-70075-207.html",
    },
    {
        "slug": "assistive-home-accessibility",
        "topic": "輔具與居家無障礙",
        "title": "輔具服務與居家無障礙環境改善",
        "keywords": "輔具,輔具租借,輔具購買,輪椅,助行器,拐杖,手杖,四腳拐,照顧床,電動床,病床,氣墊床,便盆椅,沐浴椅,洗澡椅,移位機,移位板,移位帶,爬梯機,助聽器,防壓瘡,居家無障礙,扶手,移除門檻,環境改善,智慧科技輔具,移位,移動,沐浴排泄,居家照顧床,安全看視",
        "content": (
            "輔具服務與居家無障礙環境改善可協助失能者取得租借、購買輔具及居家改善資源，"
            "例如扶手、門檻改善、環境安全調整等。輔具租賃服務強調後續清潔、維修、諮詢、"
            "個案管理與核銷等服務，地方政府會與特約單位合作提供專業建議。配合長照 3.0，"
            "自 115 年 7 月 1 日起新增智慧科技輔具每 3 年 60,000 元額度，可用於租賃"
            "移位、移動、沐浴排泄、居家照顧床、安全看視等五大面向智慧科技輔具項目。"
        ),
        "source_name": "衛福部長照專區：輔具及居家無障礙環境改善",
        "source_url": "https://1966.gov.tw/LTC/np-6453-207.html",
    },
    {
        "slug": "assistive-home-accessibility-benefit",
        "topic": "輔具與居家無障礙補助",
        "title": "輔具補助與居家無障礙空間改善補助",
        "keywords": "輔具補助,購買輔具,租借輔具,輪椅補助,購買輪椅,助行器補助,拐杖補助,照顧床補助,電動床補助,氣墊床補助,便盆椅補助,沐浴椅補助,移位機補助,爬梯機補助,助聽器補助,居家無障礙補助,無障礙空間補助,居家改善,扶手,門檻,智慧科技輔具,40000,60000",
        "content": (
            "長照給付中的輔具服務與居家無障礙改善，可協助符合資格者取得輔具租借、"
            "輔具購買及居家無障礙改善資源，例如扶手、門檻改善、環境安全調整等。"
            "輔具服務與居家無障礙改善為每 3 年額度，第一組 40,000 元、第二組 60,000 元。"
            "配合長照 3.0，自 115 年 7 月 1 日起新增智慧科技輔具每 3 年 60,000 元額度，"
            "可用於租賃移位、移動、沐浴排泄、居家照顧床、安全看視等五大面向智慧科技輔具。"
            "實際可補助項目、額度組別、租借或購買方式與核銷流程，仍需依照管中心評估與地方規定辦理。"
        ),
        "source_name": "衛福部長照專區：輔具及居家無障礙環境改善",
        "source_url": "https://1966.gov.tw/LTC/np-6453-207.html",
    },
    {
        "slug": "transport-services",
        "topic": "交通接送",
        "title": "交通接送服務",
        "keywords": "交通接送,復健交通,就醫交通,社區式服務交通接送,BD03,DA01,日照接送,巷弄長照站,輔具中心",
        "content": (
            "交通接送服務是因應長期照顧需要者移動不便而提供交通協助。社區式服務交通接送"
            "可接送長照給付對象由住家至日間照顧中心、小規模多機能、家庭托顧、巷弄長照站、"
            "文化健康站、失智社區服務據點、輔具中心等社區式服務地點；一般交通接送則可協助"
            "就醫及復健交通。每月給付額度依轄區分區約 1,680 至 2,400 元。"
        ),
        "source_name": "衛福部長照專區：交通接送服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6452-69937-207.html",
    },
    {
        "slug": "meal-nutrition-services",
        "topic": "餐食與送餐",
        "title": "餐食照顧、營養照護與送餐諮詢",
        "keywords": "送餐,餐食,餐食照顧,營養餐飲,營養照護,共餐,備餐,餵食,日間照顧餐飲,居家服務餐食",
        "content": (
            "長照服務中的餐食相關需求可由多種服務連結：居家服務可包含餵食與餐食照顧；"
            "日間照顧中心提供餐飲服務；專業服務可提供營養照護、進食與吞嚥照護；失智社區服務"
            "據點也可能提供共餐與社會參與。若使用者詢問送餐、備餐、營養餐飲或共餐，"
            "應先說明可透過 1966 或所在地照管中心評估是否能連結地方送餐、營養餐飲、"
            "居家服務或社區據點資源。各縣市送餐服務名稱、條件與可用量能可能不同，需以地方照管中心確認。"
        ),
        "source_name": "衛福部長照專區：照顧服務／專業服務／失智照護服務計畫",
        "source_url": "https://1966.gov.tw/LTC/cp-6451-69935-207.html",
    },
    {
        "slug": "foreign-caregiver-families",
        "topic": "外籍看護家庭",
        "title": "聘僱外籍看護家庭可使用的長照服務",
        "keywords": "外籍看護,外看,聘僱外看,看護,家庭看護工,照顧空窗,社區式照顧,專業服務,喘息,交通接送,輔具",
        "content": (
            "已聘僱外籍家庭看護工的被照顧者，經照管中心評估為長照需要等級第 2 級以上者，"
            "可申請專業服務、交通接送、輔具及居家無障礙環境改善、到宅沐浴車、喘息服務等。"
            "如遇申請外看過程、外看行蹤不明、轉換雇主、期滿離境或外看請假返鄉等照顧空窗，"
            "並提出相關證明文件者，視同名下未聘外看，可申請包含照顧服務在內的所有長照服務。"
            "長照 3.0 相關修法也放寬聘僱外看家庭於原核定額度下使用社區式照顧服務。"
        ),
        "source_name": "衛福部長照專區：聘僱外看家庭可使用長照服務",
        "source_url": "https://1966.gov.tw/LTC/cp-6460-69943-207.html",
    },
    {
        "slug": "long-term-care-institutions",
        "topic": "長照機構資料",
        "title": "六都長照機構資料查詢",
        "keywords": "長照機構,機構資料,行政區域,六都,臺北市,新北市,桃園市,臺中市,臺南市,高雄市,機構名稱,機構地址,連絡電話",
        "content": (
            "長照機構資料以衛福部長照服務資源地理地圖為查詢來源。"
            "本機知識庫先收錄六都部分長照機構摘要；回答時每次僅列 5 筆，"
            "且僅提供機構名稱、機構地址與連絡電話。六都以外縣市，應提供"
            "衛福部長照服務資源地理地圖連結，請使用者至官方平台查詢最新資料。"
            "官方平台：https://ltcpap.mohw.gov.tw/public/index.html"
        ),
        "source_name": "衛福部長照服務資源地理地圖",
        "source_url": "https://ltcpap.mohw.gov.tw/public/index.html",
    },
]


def seed_default_knowledge():
    repository = KnowledgeRepository()
    active_article_ids = []
    for item in DEFAULT_KNOWLEDGE:
        topic = repository.find_topic(item["slug"])
        if not topic:
            topic = Topic(name=item["topic"], slug=item["slug"])
            repository.add(topic)
            db.session.flush()
        else:
            topic.name = item["topic"]
            topic.is_active = True

        article = db.session.scalar(
            db.select(KnowledgeArticle).where(KnowledgeArticle.topic_id == topic.id)
        )
        if not article:
            article = KnowledgeArticle(topic=topic, title=item["title"])
            repository.add(article)
            db.session.flush()

        article.title = item["title"]
        article.status = "published"
        active_article_ids.append(article.id)

        version = db.session.scalar(
            db.select(KnowledgeVersion)
            .where(KnowledgeVersion.article_id == article.id)
            .order_by(KnowledgeVersion.version_number.desc())
        )
        content = f"關鍵詞：{item['keywords']}\n\n{item['content']}"
        if not version:
            version = KnowledgeVersion(article=article, version_number=1)
            repository.add(version)

        version.content = content
        version.source_name = item["source_name"]
        version.source_url = item["source_url"]
        version.issuing_authority = "衛生福利部"
        version.effective_from = date(2026, 1, 1)
        version.effective_to = None

    if active_article_ids:
        db.session.execute(
            db.update(KnowledgeArticle)
            .where(KnowledgeArticle.id.not_in(active_article_ids))
            .values(status="archived")
        )
    repository.commit()
