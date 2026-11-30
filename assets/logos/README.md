# โลโก้ ALLIED-TEK

ตอนนี้ใช้สัญลักษณ์ A ที่วาดเป็น SVG ตามภาพต้นแบบ + ตัวอักษรเป็น HTML (ใน `login/login.js`) **ซึ่งเป็นของแทนชั่วคราว**
ฟอนต์และสัดส่วนอาจไม่เหมือนโลโก้จริงของบริษัททุกจุด

ใช้โลโก้ต้นฉบับ:
1. วางไฟล์ SVG ที่ `assets/logos/allied-tek.svg` (ควรเป็น Vector ต้นฉบับจากฝ่ายการตลาด/ครีเอทีฟ ชนิดพื้นหลังโปร่งใส)
2. เพิ่มใน `config.js` ภายใน `window.APP_CONFIG`:
   ```js
   assets: { logoSvg: "assets/logos/allied-tek.svg" }
   ```
   (ถ้าใช้ทั้งโมเดลและโลโก้: `assets: { robotGlb: "...", logoSvg: "..." }`)
