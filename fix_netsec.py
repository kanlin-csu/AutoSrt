# -*- coding: utf-8 -*-
import io, shutil

PATH = "網路攻防實務.srt"

# 依序套用:多字片語在前,單字全域在後(避免互相干擾)
R = [
    # ---- 課名 / 高頻系統性 ----
    ("網路工坊", "網路攻防"),
    ("滲漏測試", "滲透測試"),
    ("戰鬥測試入門", "滲透測試入門"),
    ("滲漏", "滲透"),
    # ---- 封包 ----
    ("瘋包", "封包"), ("風報", "封包"), ("波數", "封包"), ("風暴", "封包"),
    # ---- 平台:HITCON ZeroDay ----
    ("eCom Little Day", "HITCON ZeroDay"),
    ("Hikam Little Day", "HITCON ZeroDay"),
    ("Hitcom LittleDate", "HITCON ZeroDay"),
    ("Hitcom Little Date", "HITCON ZeroDay"),
    ("抵抗利落隊", "HITCON ZeroDay"),
    ("Leader Day", "ZeroDay"),
    ("D-Low Day", "ZeroDay"),
    ("Lilo Day", "ZeroDay"), ("Lilote", "ZeroDay"),
    ("利落貸", "ZeroDay"), ("利落隊", "ZeroDay"), ("利諾隊", "ZeroDay"),
    ("Hikari都類似", "HITCON ZeroDay 這類"),
    # ---- SQL 注入(片語先)----
    ("西關影證詢", "SQL 注入"), ("西瓜影哲訊", "SQL 注入"),
    ("吸光影追訊", "SQL 注入"), ("C-Coding證訊", "SQL 注入"),
    ("吸光insertion", "SQL injection"),
    ("C口injection", "SQL injection"), ("C口Injection", "SQL injection"),
    ("C-Coin Injection", "SQL Injection"), ("C-code Injection", "SQL Injection"),
    ("C-COIN INJECTION", "SQL Injection"), ("C-Coding", "SQL"),
    ("影證詢", "注入"), ("影哲訊", "注入"), ("影追訊", "注入"),
    ("吸管injection", "SQL injection"),
    # ---- sqlmap 工具 ----
    ("C口Map", "sqlmap"), ("C-code map", "sqlmap"),
    ("西口Maple", "sqlmap"), ("西口Map", "sqlmap"),
    ("SIGO MAP", "sqlmap"), ("Sicomap", "sqlmap"), ("GeoMap", "sqlmap"),
    ("SQL Map", "sqlmap"), ("QMAP", "sqlmap"),
    ("洗口", "sqlmap"), ("SIGO", "sqlmap"),
    ("買SEACO", "MySQL"), ("MSSEACO", "MSSQL"), ("SEACO", "sqlmap"),
    ("買Sicom", "MySQL"), ("SICO 2014", "MSSQL 2014"),
    # ---- SQL / MySQL / MSSQL 關鍵字 ----
    ("買C口", "MySQL"), ("MSC口", "MSSQL"),
    ("買吸口", "MySQL"), ("免質吸口", "MSSQL"),
    ("吸口", "SQL"), ("西口", "SQL"), ("C口", "SQL"), ("吸光", "SQL"),
    # ---- xp_cmdshell ----
    ("XP Compensure", "xp_cmdshell"), ("XP-Configure", "xp_cmdshell"),
    ("XP comment share", "xp_cmdshell"), ("XP,Command,Share", "xp_cmdshell"),
    # ---- WebShell / reverse shell ----
    ("WebShare", "WebShell"), ("reverse share", "reverse shell"),
    ("反向的share", "反向的 shell"), ("拿到Share", "拿到 Shell"),
    ("塞一個share", "塞一個 shell"), ("一個雪兒", "一個 shell"),
    # ---- OWASP / 漏洞分類 ----
    ("OASPR", "OWASP"), ("All WhatsApp Top 10", "OWASP Top 10"),
    ("OWASP TAC10", "OWASP Top 10"), ("OSPATEM", "OWASP"),
    ("Vocal SS Control", "Broken Access Control"),
    ("全線公司管控私校", "存取控制失效"), ("全線管控私校", "存取控制失效"),
    ("全線管控", "存取控制"),
    ("INSECURE, DELETE, OBJECT, REFERENCE", "Insecure Direct Object Reference"),
    ("這個叫IDO", "這個叫 IDOR"),
    # ---- 工具 / 名詞 ----
    ("MetaSpoiler", "Metasploit"), ("Bursu", "Burp"),
    ("CyberKillChamp", "Cyber Kill Chain"),
    ("logu", "rockyou"), ("指點檔", "字典檔"),
    ("fibpang", "Have I Been Pwned"),
    ("WarpPriser", "Wappalyzer"), ("Dockit", "DotGit"),
    ("Shuttle", "Shodan"), ("Shutdown", "Shodan"),
    ("SenseSys", "Censys"), ("Sensease", "Censys"),
    ("ROM Transfer", "Zone Transfer"),
    ("WPP Scan", "WPScan"),
    ("beginning open ss with private key", "BEGIN OPENSSH PRIVATE KEY"),
    ("LinkedIn Server", "Linked Server"),
    ("ETC PAS WS", "/etc/passwd"), ("Ninus", "Linux"),
    ("日元lfy", "LFI"), ("lfy", "LFI"), ("LFY", "LFI"),
    ("re-catch", "reCAPTCHA"), ("LOOKATCHER", "reCAPTCHA"),
    ("用UFF", "用 ffuf"),
    ("Coside Scripting", "Cross-site Scripting"),
    ("CKFUNDER", "CKFinder"), ("CKFounder", "CKFinder"),
    ("FCKedit", "FCKeditor"), ("CKedit", "CKEditor"),
    ("CKDIT", "CKEditor"), ("CKAT", "CKEditor"),
    ("WPP", "WPScan"),
    ("買SIM", "買 SIEM"), ("IEM", "SIEM"),
    ("GIGA", ".gitignore"),
    # ---- 搜尋語法 ----
    ("木木瀏覽", "目錄瀏覽"), ("目錄全線瀏覽", "目錄瀏覽"),
    ("inUIL", "inurl"), ("引UIL", "inurl"),
    ("intest", "intext"), ("firetype", "filetype"),
    ("index.op", "index of"), ("index.of", "index of"),
    ("index.org", "index of"), ("indexof", "index of"),
    ("ATMIN", "admin"),
    # ---- DB / 連線 ----
    ("3306是Mexico", "3306 是 MySQL"), ("Mexico", "MySQL"),
    ("PHP買的", "phpMyAdmin"), ("PHP要買", "phpMyAdmin"),
    ("連線自串", "連線字串"), ("連線自傳", "連線字串"),
    ("原始母", "原始碼"),
    # ---- 職缺 / 個資 / 帳密 ----
    ("淡大校園真材博覽會", "淡大校園徵才博覽會"), ("真材博覽會", "徵才博覽會"),
    ("新增職權", "新增職缺"), ("那個職權", "那個職缺"),
    ("直缺", "職缺"), ("知缺", "職缺"),
    ("學生各資", "學生個資"),
    ("無辜輸入他人葬密", "無故輸入他人帳密"),
    ("葬密", "帳密"), ("張命測試", "帳密測試"),
    ("護照後事", "護照後四碼"), ("知道後事", "知道後四碼"),
    # ---- 法條 ----
    ("處三年以下的習徒", "處三年以下有期徒刑"),
    ("請拘役或科或病科", "拘役或科或併科"),
    # ---- 弱密碼 ----
    ("落密碼", "弱密碼"), ("落密", "弱密"), ("落掃", "弱掃"), ("落少", "弱掃"),
    # ---- 其他片語 ----
    ("把FTP剪掉", "把FTP減掉"),
    ("建態網站", "靜態網站"),
    ("二一城市", "惡意程式"), ("二維程式", "惡意程式"),
    ("戶叫CMD", "呼叫CMD"),
    ("評感覺", "憑感覺"), ("delabase", "database"),
    ("環境變速", "環境變數"), ("二進會檔", "二進位檔"),
    ("防軟體", "防毒軟體"), ("自串拼接", "字串拼接"),
    ("根本把擊沒什麼良樣", "根本靶機沒什麼兩樣"),
    ("跟把擊沒什麼兩樣", "跟靶機沒什麼兩樣"),
    ("你就去找把擊", "你就去找靶機"),
    ("不是嗨客", "不是駭客"),
    ("這是Hike真的", "這是駭客真的"),
    ("一隻檔案", "一支檔案"), ("這幾隻檔案", "這幾支檔案"),
    ("一隻登入的API", "一支登入的 API"),
    ("是Map,這個不用講", "是 Nmap,這個不用講"),
    ("最有名的當然是Map", "最有名的當然是 Nmap"),
    ("一定都會教Map", "一定都會教 Nmap"),
    # ---- 單字全域(最後)----
    ("工坊", "攻防"),
    ("全線", "權限"),
    ("城市", "程式"),
    ("二一", "惡意"),
    ("各資", "個資"),
    ("自串", "字串"),
    ("把擊", "靶機"),
    ("WebShare", "WebShell"),
    ("WAV", "WAF"),
    ("隻檔案", "支檔案"), ("隻API", "支API"), ("隻", "只"),
    ("Hike", "駭客"), ("嗨客", "駭客"),
]

shutil.copyfile(PATH, PATH.rsplit(".srt", 1)[0] + ".raw.srt")
t = io.open(PATH, encoding="utf-8").read()
n = 0
for a, b in R:
    c = t.count(a)
    if c:
        t = t.replace(a, b); n += c
io.open(PATH, "w", encoding="utf-8").write(t)
print(f"{PATH}: {n} replacements; backup -> 網路攻防實務.raw.srt")
