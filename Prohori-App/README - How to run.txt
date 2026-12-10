PROHORI — কীভাবে চালাবে (কোনো hosting বা install লাগবে না)
================================================================

সবচেয়ে সহজ উপায় (Windows):
  1. zip ফাইলটা Extract করো (Right click → Extract All)।
  2. "Start Prohori.bat" ফাইলে double-click করো।
  3. Browser-এ Prohori খুলে যাবে। কালো যে window-টা খুলবে, app ব্যবহারের সময় সেটা খোলা রেখো।

  • Computer-এ Python থাকলে app চলবে http://localhost:8000 ঠিকানায়, আর উপরের "Install"
    button দিয়ে laptop-এ desktop app হিসেবেও বসানো যাবে।
  • Python না থাকলেও সমস্যা নেই: app সরাসরি index.html থেকে খুলবে, সব feature চলবে।

আরও সহজ: "index.html" ফাইলে double-click করলেই app খুলে যায় (Chrome বা Edge-এ খোলাই ভালো)।

Mac / Linux: start-prohori.sh চালাও (Terminal-এ: sh start-prohori.sh)।

Demo-তে QR scan দেখাতে:
  • Laptop-এ app খুলে "#stickers" page-এ যাও (Check a QR → "Use our demo QR stickers")।
  • Laptop-এর webcam দিয়ে: অন্য একটা tab-এ "Check a QR" → "Scan QR with camera" চাপো,
    তারপর phone-এ sticker-এর ছবি তুলে webcam-এর সামনে ধরো।
  • অথবা sticker-এর screenshot নিয়ে "Upload a photo" দিয়ে দাও। এতে camera লাগে না।

খেয়াল রাখো: ফাইলগুলো যেভাবে আছে সেভাবেই একই folder-এ রেখো (index.html, icons, manifest)।
