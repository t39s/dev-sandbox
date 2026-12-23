# S01 — Исследование доступных каналов получения сообщений ChatGPT

Дата: 2026-12-23. По поручению владельца выполнен поиск внешних материалов после [эксперимента A/B](S01_PYTHON_CHAT_ACCESS.md). Метод: обзор официальных источников OpenAI, Apple, Playwright и заявлений авторов открытых инструментов. Практические проверки не проводились.

## Документированные каналы
- Экспорт ChatGPT: ZIP включает данные истории в JSON, актуальный просмотрщик index.html (старые экспорты могут содержать chat.html). Запрос через настройки или Privacy Portal. Срок до 7 дней. Самостоятельный экспорт доступен в персональных Free/Go/Plus/Pro и отдельных Edu, недоступен в Business/Enterprise/Healthcare. Python может обрабатывать полученный файл локально без генеративного посредника. Точный охват сложной вёрстки и версий сообщений требует проверки; это не непрерывный доступ и не выгрузка одного чата.
- OpenAI Conversations API: создание и чтение элементов бесед, принадлежащих API Platform, в том числе Python SDK. Не документирован как канал чтения уже существующей беседы пользовательского ChatGPT. API и ChatGPT оплачиваются отдельно.
- Compliance Platform: официальная возможность для Enterprise/Edu. Документирована доступность покрываемых записей пользовательских запросов и ответов агента, в том числе поддерживаемых облачных Work-сессий. Workspace Owner может предоставить Conversation messages permission специальному ключу. Наличие Enterprise само по себе не даёт прав, необходимо подтвердить роль, workspace, цель, разрешение и охват; ключ не передавать в чат и не сохранять в GitHub. Предпочитать узкие права чтения, не получать данные других участников. Не доказано, что конкретный текущий чат, его форматы и ветки покрываются. API reference доступен через Admin Console; схема конкретного запроса не проверена.
- Shared link: официальная функция создания снимка персонального чата на момент публикации, последующие сообщения не включаются автоматически. У персонального аккаунта доступ имеет любой обладатель ссылки; у управляемого рабочего пространства ограничен допустимыми участниками. Не рекомендовать публичное распространение рабочих бесед. Это способ просмотра, а не документированный Python API.
- Safari: официальный механизм Apple Shortcuts позволяет запустить JavaScript в активной странице Safari и передать его результат дальше. Потенциальная техническая возможность для iPhone/iPad, но не разрешение на автоматизированное извлечение из ChatGPT; полнота DOM, сложной разметки и совместимость не установлены.
- Playwright Python: поддерживает подключение к предоставленному экземпляру Chromium по CDP. Нужен реально доступный браузер и разрешённая интеграция. Предыдущий эксперимент этого условия не обеспечил; наличие библиотеки не означает доступ к текущему Safari. Сторонние расширения заявляют экспорт Markdown/JSON/HTML; используют DOM или недокументированные интерфейсы; заявленная работоспособность не проверялась. Виртуализация может делать доступный DOM неполным.
- Условия OpenAI для потребительских аккаунтов (ROW и Европа) запрещают автоматизированное/программное извлечение данных или output, кроме разрешённых каналов; управляемый аккаунт подчинён соглашению и политике организации. Не разрабатывать несанкционированный скрейпинг, не получать токены из браузера.

## Вывод и рекомендация (предложение AI)
Нужны отдельно исходное содержание реплик, формат их представления, и визуальное отображение (HTML/вёрстка) — ни JSON, ни DOM сами по себе не гарантируют полную реконструкцию всех интерактивных компонентов. Проверять каждую требуемую форму на искусственном тесте.

Приоритетная следующая развилка — установить, находится ли исследуемый чат в подходящем рабочем пространстве Enterprise/Edu и есть ли у владельца законные организационные полномочия для Compliance API. Если нет, оценить официальный пользовательский экспорт как эталон, а потребность в оперативном экспорте отдельной беседы сформулировать для поддержки OpenAI. При требовании визуального архива можно отдельно рассмотреть сохранение страницы в PDF штатными средствами Safari, но это не исходный HTML, полнота и дословность не гарантированы.

Исследование не доказывает прямой доступ Python в текущем чате. Новых экспериментов, изменений доступа или ключей не выполнялось.

## Источники
1. [OpenAI: Exporting ChatGPT history and data](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)
2. [OpenAI: Conversations API — Python list items](https://developers.openai.com/api/reference/python/resources/conversations/subresources/items/methods/list)
3. [OpenAI: API conversation state](https://developers.openai.com/api/docs/guides/conversation-state?api-mode=responses)
4. [OpenAI: Compliance Platform for Enterprise and Edu](https://help.openai.com/en/articles/9261474-openai-compliance-platform-for-enterprise-and-edu-customers)
5. [OpenAI: Managing Admin keys](https://help.openai.com/en/articles/20001407-managing-admin-keys-in-admin-console)
6. [OpenAI: ChatGPT admin FAQ](https://learn.chatgpt.com/docs/enterprise/work-admin-faq)
7. [OpenAI: Compliance Logs Platform quickstart](https://developers.openai.com/cookbook/examples/chatgpt/compliance_api/logs_platform)
8. [OpenAI: Sharing conversations](https://help.openai.com/en/articles/7925741-sharing-conversations-and-scheduled-tasks-in-chatgpt)
9. [Apple: Run JavaScript on Webpage](https://support.apple.com/en-euro/guide/shortcuts/apd218e2187d/ios)
10. [Playwright Python: BrowserType](https://playwright.dev/python/docs/api/class-browsertype)
11. [ChatGPT & Claude Conversation Exporter — заявления авторов](https://github.com/maks-bond/chatgpt-conversation-exporter)
12. [OpenAI: Europe Terms of Use](https://openai.com/policies/eu-terms-of-use/)
13. [OpenAI: Terms of Use](https://openai.com/policies/row-terms-of-use/)
14. [OpenAI: Data access for a managed account](https://help.openai.com/en/articles/20001067-data-access-for-your-managed-chatgpt-account)
15. [Apple: Save a webpage as PDF](https://support.apple.com/guide/iphone/annotate-and-save-a-webpage-as-a-pdf-iphfd5b616b5/ios)
16. [OpenAI: ChatGPT and API billing](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)
