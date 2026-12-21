# Features

| id | status | summary | path | depends_on | conflicts_with | ssot |
|----|--------|---------|------|------------|----------------|------|
| auth | shipped | تسجيل دخول بالبريد وكلمة السر، كوكي HttpOnly، 3 أدوار | backend/app/routers/auth.py | — | — | backend/app/deps.py |
| projects | shipped | إنشاء وتعديل وأرشفة المشاريع وأعضاؤها | backend/app/routers/projects.py | auth | — | backend/app/models.py |
| epics-requirements | shipped | Epics بأولوية، متطلبات بمعايير قبول وفلاتر وحالة محسوبة | backend/app/routers/requirements.py | projects | — | backend/app/services.py |
| sprints | shipped | سبرنتات، إضافة وإزالة متطلبات، لوحة حالة مباشرة، مهام | backend/app/routers/sprints.py | epics-requirements | — | backend/app/services.py |
| test-cases | shipped | حالات اختبار بخطوات مرتبة، ربط بالمتطلبات، نسخ | backend/app/routers/testing.py | epics-requirements | — | backend/app/routers/testing.py |
| execution | shipped | تشغيل الاختبارات، نتيجة كل خطوة، حالة مشتقة، سجل لا يُعدَّل | backend/app/routers/testing.py | test-cases | — | `derive_result` in testing.py |
| evidence | shipped | ملفات إثبات لنتيجة الاختبار (صورة، PDF، نص) داخل قاعدة البيانات | backend/app/routers/testing.py | execution | — | `detect_type` in testing.py, tests/test_attachments.py |
| reports | shipped | مؤشرات الجودة وجدول التتبع | backend/app/routers/reports.py | execution | — | backend/app/services.py |
| probes | shipped | `/healthz` و`/readyz` بدون تسجيل دخول | backend/app/main.py | — | — | backend/app/main.py |
| ui | shipped | واجهة React تُخدم من نفس الحاوية | frontend/src | — | — | frontend/src/App.tsx |
