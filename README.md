# ไฟล์ตั้งต้นของ repo แหล่งโมดูลทางการ (MP-11, #156)

เนื้อหาของโฟลเดอร์นี้คือของ repo สาธารณะ `opensource-technology/module-marketplace` ที่ยังไม่ได้สร้าง ([21](../../../docs/21-module-marketplace.md), D38) คัดลอกทั้งโฟลเดอร์ (รวม `.github/`) ไปเป็นรากของ repo นั้น

```text
list.json      รายการที่คนแก้: ใบรับรองกุญแจใช้งาน ผู้พัฒนา โมดูล รุ่น
files/<รหัส>/<รุ่น>/   <รหัส>-<รุ่น>.jar, .jar.sig, -sources.jar
build.py       ตรวจไฟล์และลายเซ็น แล้วสร้างเว็บที่เผยแพร่ (marketplace.json + files/)
roots/         กุญแจสาธารณะของกุญแจรากทั้งสอง (สำเนาของ spec/marketplace/roots/)
tools/         hos-key.jar, hos-module.jar และ SHA256SUMS (tools/README.md)
.github/workflows/  check (ทุก PR) และ publish (หลัง merge และทุกวันจันทร์)
```

`sequence`, `issued`, `expires` และ URL, SHA-256, ขนาดของไฟล์ `build.py` เติมเอง ไม่ใส่ใน `list.json`

jar, `.sig` และไฟล์ซอร์สเผยแพร่บน Pages ใต้ host เดียวกับรายการ (D38) เพราะตัวติดตั้งไม่ตาม redirect ของ GitHub Release ไฟล์อยู่ใน git ของ repo นี้: GitHub จำกัดไฟล์ละ 100 MB และเว็บ Pages รวม 1 GB

## ขั้นที่ผู้ดูแลทำเอง (ตามลำดับ)

1. **ยืนยันโดเมนในองค์กร GitHub:** Settings ของ org → Pages → Add a domain `hospital-os.com` แล้วเพิ่ม TXT ที่ GitHub ให้ (ชื่อขึ้นต้น `_github-pages-challenge-opensource-technology`) ที่ผู้ให้บริการ DNS
2. **สร้าง repo** สาธารณะ `opensource-technology/module-marketplace` ใส่ไฟล์ชุดนี้
3. Settings → Pages: Source = **GitHub Actions**, Custom domain = `modules.hospital-os.com`
4. DNS: เพิ่ม `CNAME modules → opensource-technology.github.io` รอ GitHub ตรวจผ่านแล้วเปิด **Enforce HTTPS**
5. Settings → Environments → สร้าง `signing`: **Required reviewers** (ผู้ดูแลแหล่งและผู้สำรอง) จำกัด branch เป็น `main`
6. Settings → Branches/Rules: `main` ต้องผ่าน PR มีผู้อนุมัติ และ check `check` ผ่าน
7. **กุญแจใช้งาน** (ผู้ถือรากทำบนเครื่องไม่ต่อเครือข่าย, [22](../../../docs/22-key-ceremony.md) ข้อ 5): `keygen` กุญแจ `marketplace-<ปี>` แล้ว `certify` ด้วยรากหลัก
8. ใส่ secret ของ environment `signing`: `MARKETPLACE_KEY` (เนื้อหาทั้งไฟล์ `.key`) และ `MARKETPLACE_KEY_PASSPHRASE` แล้วลบสื่อชั่วคราว
9. PR แรก: ใบรับรองใน `signingKeys`, ผู้พัฒนา `hospital-os` พร้อมกุญแจสาธารณะของผู้พัฒนา (`hos-module keygen`, กุญแจลับของผู้พัฒนาเก็บนอก repo และนอก CI ของ repo นี้), `tools/`, และ `egfr`
10. หลัง merge อนุมัติงาน `publish` แล้วตรวจจากเครื่องอื่น: `hos module install egfr`

## ส่งรุ่นใหม่ของโมดูล (PR ด้วยมือ)

```bash
V=1.0.0; D=files/egfr/$V; mkdir -p $D
cp <jar ที่ build จาก tag> $D/egfr-$V.jar
java -jar tools/hos-module.jar sign --key <กุญแจผู้พัฒนา> --jar $D/egfr-$V.jar
git -C <hospital-os-web> archive --format=zip <tag> modules/egfr > $D/egfr-$V-sources.jar
```

แล้วเพิ่มใน `list.json`:

```json
{ "id": "egfr", "publisher": "hospital-os", "tier": "official",
  "name": { "th": "ค่าการกรองของไต (eGFR)", "en": "eGFR" },
  "releases": [ { "version": "1.0.0", "released": "<วันที่>", "sdk": "<ค่า sdk ใน manifest>" } ] }
```

ตรวจในเครื่อง: `python3 build.py --out dist --check`

**ห้ามแก้หรือลบไฟล์ของรุ่นที่เผยแพร่แล้ว** รุ่นที่มีปัญหาใส่ `"revoked": { "date": "<วันที่>", "reason": "<เหตุ>" }` ในรุ่นนั้น

## ประจำ

- ทุกวันจันทร์มีงาน `publish` รออนุมัติ รายการหมดอายุใน 30 วัน ถ้าไม่อนุมัติ 4 ครั้งติด ไซต์จะติดตั้งหรืออัปเดตไม่ได้ (โมดูลที่ติดตั้งแล้วยังทำงาน)
- หมุนกุญแจใช้งานทุกปีและเหตุฉุกเฉินตาม [22](../../../docs/22-key-ceremony.md) ข้อ 6, 7
- ก่อนเปิดจริง ปักรุ่นของ action ใน workflow ด้วย commit SHA
