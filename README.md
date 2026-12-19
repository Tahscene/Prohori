<div align="center">

<img src="Prohori-App/icons/icon-512.png" alt="Prohori logo" width="120">

<h1>Prohori (প্রহরী)</h1>

<p><b>Bangla QR Ecosystem Threat Intelligence and Fraud Campaign Correlation Platform</b></p>

<p>Scan a QR before you pay. Catch fake stickers and phishing links. Help banks stop the gangs behind them.<br>
<i>QR-এ টাকা দেওয়ার আগে যাচাই করুন। প্রতারক চক্র ধরুন আগেভাগেই।</i></p>

<p>
<a href="https://tahscene.github.io/Prohori/Prohori-App/"><img src="https://img.shields.io/badge/Live%20app-Open%20Prohori-D9B25C?style=for-the-badge&labelColor=0F0F0E" alt="Open the live app"></a>
<img src="https://img.shields.io/badge/PWA-Installable-D9B25C?style=for-the-badge&labelColor=0F0F0E" alt="Installable PWA">
<img src="https://img.shields.io/badge/Works-Offline-D9B25C?style=for-the-badge&labelColor=0F0F0E" alt="Works offline">
</p>

<p>
<a href="#features">Features</a> ·
<a href="#screenshots">Screenshots</a> ·
<a href="#try-it-with-demo-qr-codes">Demo QR codes</a> ·
<a href="#how-to-use">How to use</a> ·
<a href="#tech-stack">Tech stack</a>
</p>

</div>

<br>

<table>
<tr>
<td width="62%" valign="top">

<h3>What is Prohori?</h3>

<p>Bangla QR became mandatory at every merchant point in Bangladesh, and every printed QR sticker is now a target. Fraudsters paste a fake sticker over a real shop's QR, or print QR codes that open phishing sites asking for a PIN or OTP.</p>

<p><b>Prohori</b> works for two kinds of people:</p>

<ul>
<li><b>Customers and shops:</b> scan any QR and get a clear <b>Safe to pay</b> or <b>Do not pay</b> before any money moves.</li>
<li><b>Bank fraud teams:</b> separate complaints are linked by shared accounts, phones, IPs and QR codes into ranked fraud cases, with evidence and a ready report.</li>
</ul>

<p><sub>Demo with made up data only. No real customer, account or payment information is used.</sub></p>

</td>
<td width="38%" align="center" valign="top">

<img src="open-on-phone.png" alt="QR code to open Prohori" width="200"><br>
<b>Scan to open on your phone</b><br>
<sub>tahscene.github.io/Prohori/Prohori-App</sub>

</td>
</tr>
</table>

<h2 id="features">✨ Features</h2>

<table>
<tr>
<td width="50%" valign="top">

<h4>📱 For customers</h4>

<ul>
<li><b>Scan with camera</b> or upload a photo of any QR</li>
<li><b>Fake sticker check:</b> compares the receiving account and QR ID with the shop's registered ones</li>
<li><b>Tamper check:</b> verifies the CRC checksum of the EMVCo payload</li>
<li><b>Phishing QR (quishing) check:</b> rules plus an AI model judge any web link inside a QR</li>
<li><b>Reported before warning</b> if the account or link is already in a fraud case</li>
<li><b>One minute fraud report</b> with a reference number</li>
<li>Type the details by hand if scanning is not possible</li>
</ul>

</td>
<td width="50%" valign="top">

<h4>🏦 For bank fraud teams</h4>

<ul>
<li><b>Dashboard</b> with fraud groups to review, complaints and the riskiest cases first</li>
<li><b>Fraud cases</b> ranked by a 0 to 100 risk score with a confidence level</li>
<li><b>Case panel:</b> summary, evidence, linked clues, analyst decision and a ready report</li>
<li><b>QR intelligence:</b> phishing domains, hosting IPs and QR campaigns grouped together</li>
<li><b>Investigate:</b> search any account, phone, IP, QR, shop or case</li>
<li><b>Connection map:</b> graph of how complaints are linked</li>
<li>Normal shared things, like a mall's WiFi, are ignored to avoid false alarms</li>
</ul>

</td>
</tr>
<tr>
<td valign="top">

<h4>🧠 Explainable intelligence</h4>

<ul>
<li>Every risk score shows its reasons in plain words</li>
<li>Risk score: complaints (30) · same account (25) · fake QR (20) · recent (15) · same phone or IP (10)</li>
<li>Random Forest model runs fully inside the browser</li>
<li>A person always makes the final decision; Prohori never blocks an account by itself</li>
</ul>

</td>
<td valign="top">

<h4>⚡ App experience</h4>

<ul>
<li>Installable on iPhone and Android home screen</li>
<li>Works offline after the first visit</li>
<li>Light and dark mode, black and gold design</li>
<li>Bottom tabs on phone, sidebar on computer</li>
<li>One single HTML file, no server and no login</li>
</ul>

</td>
</tr>
</table>

<h3>📊 Results on the demo data</h3>

<table>
<tr><th align="left">Test</th><th>Result</th></tr>
<tr><td>Fraud groups found (4 hidden in the data)</td><td align="center"><b>4 of 4</b></td></tr>
<tr><td>False alarms on innocent complaints</td><td align="center"><b>0%</b></td></tr>
<tr><td>Phishing links caught (rules plus AI, on unseen links)</td><td align="center"><b>99%</b></td></tr>
<tr><td>Fraud accounts, phones and QR codes flagged</td><td align="center"><b>All planted ones, no innocent ones</b></td></tr>
</table>

<p><sub>These numbers come from synthetic test data. They show the method works as designed; they are not a measurement on real bank data.</sub></p>

<h2 id="screenshots">📸 Screenshots</h2>

<p align="center">
<img src="phone-scan.png" alt="Scan page" width="200">&nbsp;
<img src="phone-result.png" alt="Do not pay result" width="200">&nbsp;
<img src="phone-cases.png" alt="Fraud cases" width="200">&nbsp;
<img src="phone-qrintel.png" alt="QR intelligence" width="200">
</p>
<p align="center"><sub>Scan · Do not pay result · Fraud cases · QR intelligence</sub></p>

<p align="center">
<img src="desktop-scan.png" alt="Prohori on a computer" width="49%">
<img src="desktop-dashboard.png" alt="Bank dashboard" width="49%">
</p>
<p align="center"><sub>Scan page and bank dashboard on a computer</sub></p>

<h2 id="try-it-with-demo-qr-codes">🔍 Try it with demo QR codes</h2>

<p>Open Prohori on your phone, tap <b>Scan QR with camera</b>, and point it at these codes on your screen.</p>

<table align="center">
<tr>
<td align="center"><img src="demo-genuine-qr.png" alt="Genuine payment QR" width="170"></td>
<td align="center"><img src="demo-fake-qr.png" alt="Fake payment QR" width="170"></td>
<td align="center"><img src="demo-phishing-qr.png" alt="Phishing link QR" width="170"></td>
</tr>
<tr>
<td align="center">✅ <b>Genuine shop QR</b><br><sub>Dhaka Fresh Mart</sub><br>Result: <b>Safe to pay</b></td>
<td align="center">❌ <b>Fake sticker</b><br><sub>Says ABC Store, pays ACC-9009</sub><br>Result: <b>Do not pay</b></td>
<td align="center">⚠️ <b>Phishing link</b><br><sub>Fake bKash bonus site</sub><br>Result: <b>Do not open</b></td>
</tr>
</table>

<p><sub>More test stickers are inside the app under <b>More → Demo QR stickers</b>. None of these codes can pay anyone.</sub></p>

<h2 id="backend">🖥️ Run with the backend</h2>

<p>The backend is a small Python server (standard library only, SQLite database) that serves the app and stores customer reports.</p>

<pre><code>python3 backend/server.py          # then open http://localhost:8000
</code></pre>

<ul>
<li>Anyone can send a report (no account needed). Reports are stored in <code>backend/prohori.db</code>.</li>
<li>Every report becomes an incident. The backend (<code>backend/correlate.py</code>) links incidents that share an account, device, IP or QR into fraud cases and re-scores them, so the dashboard, case list, connection map and case counts update as reports arrive. The demo shops, payments and first 17 incidents come from <code>backend/seed.json</code>.</li>
<li>Every check made on the Scan page is saved. The <b>QR intelligence</b> page counts them together with the demo history, and groups dangerous links that point at the same server into phishing campaigns (<code>backend/qr.py</code>).</li>
<li>Only an admin can see the dashboard and the <b>Customer reports</b> page, which updates by itself. The server checks the admin's sign-in before it returns any report.</li>
<li>Default admin: <code>admin@gmail.com</code> / <code>123456</code>. Change it with <code>PROHORI_ADMIN_PASSWORD=... python3 backend/server.py</code> before the first run.</li>
<li>Without the backend (for example on GitHub Pages) the app still works, but reports and accounts stay in the visitor's own browser.</li>
</ul>

<h2 id="how-to-use">🚀 How to use</h2>

<details open>
<summary><b>On iPhone</b></summary>
<br>
<ol>
<li>Open <a href="https://tahscene.github.io/Prohori/Prohori-App/">tahscene.github.io/Prohori/Prohori-App</a> in <b>Safari</b></li>
<li>Tap <b>Share</b>, then <b>Add to Home Screen</b>, then <b>Add</b></li>
<li>Open Prohori from the home screen icon</li>
<li>Tap <b>Scan QR with camera</b> and allow the camera</li>
</ol>
</details>

<details>
<summary><b>On Android</b></summary>
<br>
<ol>
<li>Open the link in <b>Chrome</b></li>
<li>Tap <b>Install app</b> (or menu ⋮, then <b>Add to Home screen</b>)</li>
<li>Open Prohori and tap <b>Scan QR with camera</b></li>
</ol>
</details>

<details>
<summary><b>On a computer, without internet</b></summary>
<br>
<ol>
<li>Download this repository (<b>Code → Download ZIP</b>) and unzip it</li>
<li>Open the <code>Prohori-App</code> folder and double click <code>index.html</code>, it opens in your browser</li>
<li>Optional, to install it as an app: run <code>Start Prohori.bat</code> on Windows or <code>start-prohori.sh</code> on Mac or Linux, then open <code>http://localhost:8000</code></li>
</ol>
</details>

<h4>Where to find things</h4>

<table>
<tr><th align="left">Tab</th><th align="left">What it does</th></tr>
<tr><td>📷 <b>Scan</b></td><td>Check a QR before paying</td></tr>
<tr><td>🏠 <b>Dashboard</b></td><td>Bank overview: fraud groups to review and complaints</td></tr>
<tr><td>📋 <b>Cases</b></td><td>Ranked fraud groups; tap one for evidence and the report</td></tr>
<tr><td>📊 <b>QR intel</b></td><td>Phishing QR links, domains and campaigns</td></tr>
<tr><td>⋯ <b>More</b></td><td>Report fraud, Investigate, Connection map, Demo stickers, About and FAQ, Accuracy, For banks, theme</td></tr>
</table>

<h2 id="tech-stack">🛠️ Tech stack</h2>

<table>
<tr><th align="left">Layer</th><th align="left">Tools</th></tr>
<tr><td><b>Web app</b></td><td>HTML5, CSS3, Vanilla JavaScript (single file, no framework)</td></tr>
<tr><td><b>App install and offline</b></td><td>Progressive Web App: Web App Manifest, Service Worker cache</td></tr>
<tr><td><b>QR reading</b></td><td>jsQR (camera and photo decoding), getUserMedia camera API</td></tr>
<tr><td><b>QR making</b></td><td>qrcode generator (demo stickers)</td></tr>
<tr><td><b>Payment QR format</b></td><td>EMVCo merchant presented QR (tag length value fields) with CRC16 CCITT checksum, as used by Bangla QR</td></tr>
<tr><td><b>Phishing detection</b></td><td>17 URL features (brand look alike, suspicious domain ending, short links, raw IP, keywords and more), rule score, threat feed, hosting IP enrichment</td></tr>
<tr><td><b>Machine learning</b></td><td>Python scikit-learn Random Forest, exported to JSON and run in the browser</td></tr>
<tr><td><b>Correlation engine</b></td><td>Python, pandas, NetworkX (entity graph, connected components)</td></tr>
<tr><td><b>Analyst console (full project)</b></td><td>Streamlit, Plotly, PyVis, fpdf2 PDF reports, SQLite</td></tr>
<tr><td><b>Data</b></td><td>Synthetic seeded data: 25 shops, 150 payments, 17 complaints, 373 QR scans, 1,249 training links</td></tr>
</table>

<p>
<img src="https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white" alt="HTML5">
<img src="https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white" alt="CSS3">
<img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black" alt="JavaScript">
<img src="https://img.shields.io/badge/PWA-5A0FC8?style=flat-square&logo=pwa&logoColor=white" alt="PWA">
<img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" alt="scikit-learn">
<img src="https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white" alt="pandas">
<img src="https://img.shields.io/badge/NetworkX-2C5BB4?style=flat-square" alt="NetworkX">
<img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit">
<img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
</p>

<h2>🧭 How it works</h2>

<p align="center"><b>Read the QR</b> → <b>Check the account, QR ID and link</b> → <b>Collect clues from complaints</b> → <b>Link and rank into cases</b> → <b>Analyst decides</b></p>

<ol>
<li><b>Read:</b> the camera or a photo gives the QR text.</li>
<li><b>Check:</b> a payment QR is matched with the shop registry; a web link is scored by rules and the AI model.</li>
<li><b>Collect:</b> each complaint gives clues: receiving account, phone, internet address, QR code.</li>
<li><b>Link:</b> complaints that share a real clue become one case; public things seen at many shops are ignored.</li>
<li><b>Rank:</b> each case gets a risk score, a confidence level and the reasons, ready for the analyst.</li>
</ol>

<h2>📁 Files</h2>

<pre>
Prohori/
├── Prohori-App/
│   ├── index.html              the whole app (data, logic and design in one file)
│   ├── manifest.webmanifest    app name, icons and colours for install
│   ├── sw.js                   service worker for offline use
│   ├── icons/                  app icons
│   ├── Start Prohori.bat       run locally on Windows
│   └── start-prohori.sh        run locally on Mac or Linux
├── README.md                   this page
└── *.png                       screenshots and demo QR codes shown on this page
</pre>

<hr>

<div align="center">
<img src="Prohori-App/icons/icon-192.png" alt="" width="40"><br>
<b>Prohori</b> · প্রহরী · built as a Cyber Threat Intelligence project<br>
<sub>Third party libraries: jsQR (Apache 2.0), qrcode generator (MIT)</sub>
</div>
