# API Chat Ostart

Документация восстановлена 25.11.2026 по локальной копии сайта `BotFather · Chat Ostart.html`, сборке `BotFather · Chat Ostart_files/app.js` и исходникам TypeScript из `app.js.map`.

**Область полноты:** перечислены все обнаруженные во фронтенде HTTP-операции, динамически собираемые маршруты и WebSocket-команды. Серверных исходников, OpenAPI и записей сетевых ответов в папке нет. Поэтому это полный перечень API, видимого данному клиенту, а не гарантия полного перечня серверных методов. Скрытые административные методы, внешнее Bot API и серверные интеграции из этой копии восстановить нельзя.

## Содержание

1. [Общие правила](#общие-правила)
2. [Вход, сессии и bootstrap](#вход-сессии-и-bootstrap)
3. [Пользователи и профиль](#пользователи-и-профиль)
4. [Чаты и участники](#чаты-и-участники)
5. [Сообщения, поиск и события](#сообщения-поиск-и-события)
6. [Запланированные сообщения](#запланированные-сообщения)
7. [Обычные вложения](#обычные-вложения)
8. [Файлы в управляемом хранилище](#файлы-в-управляемом-хранилище)
9. [Стикеры](#стикеры)
10. [Задачи Todo](#задачи-todo)
11. [Боты, callback и управленческие действия](#боты-callback-и-управленческие-действия)
12. [Карточки PM](#карточки-pm)
13. [Карточки внешнего файлового сервиса](#карточки-внешнего-файлового-сервиса)
14. [Уведомления и Push](#уведомления-и-push)
15. [Настройки пространства](#настройки-пространства)
16. [Баг-репорты и экспорт](#баг-репорты-и-экспорт)
17. [WebSocket](#websocket)
18. [Схемы данных](#схемы-данных)
19. [Ограничения и неизвестные части](#ограничения-и-неизвестные-части)
20. [Источники проверки](#источники-проверки)

## Общие правила

- Основной адрес: `https://chat.ostart.ru`. Пути `/v1/...` ниже отсчитываются от этого origin.
- Отдельный сервис файлов: `https://f.ostart.ru`.
- HTTP-метод указан явно; `GET` не отправляет тело. Все `{id}`, `{conversationId}`, `{messageId}`, `{userId}` и подобные обозначения — параметры пути типа `string`. Для Chat обычно используются UUID; PM task ID — положительное десятичное число в строке.
- Query-параметры передаются в URL. Их числовые и логические значения сериализуются в строки. JSON-примеры типов ниже описаны в синтаксисе TypeScript: это **схемы**, а не готовые JSON-тела.
- `field?: T` означает необязательное поле в клиентском типе; `T | null` — поле допускает явный `null`. Эти обозначения не взаимозаменяемы.
- В таблицах перечислены поля, реально отправляемые или читаемые клиентом. Указанное тело отражает конкретный вызов, а не доказанную серверную обязательность каждого поля. Значения по умолчанию и дополнительные допустимые поля без серверного кода неизвестны.
- Основной клиент использует cookie-аутентификацию (`credentials: 'same-origin'`). Имя cookie и срок её действия в исходниках не раскрыты. Bearer-токен в этом клиенте не применяется.
- Для изменяющих запросов после входа добавляется `X-CSRF-Token: <bootstrap.csrf_token>`; для `GET`/`HEAD` он не добавляется. У входа до bootstrap этого заголовка нет. Подтверждение recovery отправляется напрямую без CSRF-заголовка.
- JSON-тела: `Content-Type: application/json`. Двоичные загрузки: `Content-Type: application/octet-stream`, тело — непосредственно байты файла, **не** multipart и не Base64.
- `seq`, `revision`, `snapshot_revision`, `last_revision` и прочие счётчики последовательности передаются строками. Клиент сравнивает их через `BigInt`; преобразование в JS `number` может потерять точность.
- Даты — строки. Для обычных сообщений используется ISO-совместимое время; `send_at` и время паузы клиент отправляет через `Date.toISOString()`. Особые форматы PM описаны ниже.
- `version` — версия объекта для изменения/удаления/восстановления. `membership_epoch_id` и `membership_epoch` привязывают операцию к текущему периоду доступа к чату. Это разные имена полей, подменять одно другим нельзя.
- `attempt_id`, `attemptId`, `reserveAttempt`, `content_attempt`, `sendAttempt`, `client_message_id`, `client_request_id` — реальные, отличающиеся по написанию поля. Клиент генерирует для них UUID. Их назначение — идентификация конкретной операции; универсальная серверная гарантия идемпотентности из фронтенда не следует.

### Неизвестные ответы и ошибки

В таблицах **«JSON, поля неизвестны»** означает, что клиент дожидается успешного ответа и разбирает JSON, но не использует его поля. Это **не** означает пустой объект, отсутствие тела или `204`. Общий обработчик требует корректный JSON даже для успешных DELETE. Исключение — recovery confirm, где явно поддержан `204 No Content`. Точные успешные HTTP-статусы остальных методов неизвестны.

Обычная ошибка Chat, которую умеет читать клиент:

```ts
{ error?: { code?: string; message?: string } }
```

При ошибке HTTP клиент сохраняет `response.status`, читает `error.code` и `error.message`. Если шлюз вернул HTML, статус всё равно сохраняется. Невалидный JSON в успешном ответе даёт локальную ошибку `INVALID_RESPONSE`.

Коды, которые клиент явно обрабатывает: `SESSION_CONFLICT` (вход), `OWNER_REQUIRED` (выход владельца из чата), `RESYNC_REQUIRED` (нужен новый снимок истории), `NOT_FOUND` (в том числе закрытый доступ/отсутствующий метод), `INTERNAL_ERROR`, `NETWORK_ERROR`. Это не полный серверный справочник кодов, и соответствие каждого кода HTTP-статусу здесь не установлено.

## Вход, сессии и bootstrap

| Метод | Путь | Вход | Ответ / поведение |
|---|---|---|---|
| GET | `/v1/bootstrap` | Без query и тела | `Bootstrap` |
| GET | `/v1/auth/zoan/start` | Клиент не добавляет параметры | Навигация браузера для входа через Ostart; точная цепочка редиректов и callback-маршрут неизвестны |
| POST | `/v1/auth/email-code/request` | `{ email: string }`, email обрезается по краям | JSON, поля неизвестны; отправляет код входа |
| POST | `/v1/auth/email-code/verify` | `{ email: string; code: string }`; UI ожидает 6 цифр | JSON, поля неизвестны; далее клиент заново получает bootstrap |
| POST | `/v1/auth/recovery/prepare` | `{}` | `{ challenge: string }` |
| POST | `/v1/auth/recovery/confirm` | `{ challenge: string }` из prepare | `204` без тела поддерживается явно; при ином статусе ответ проходит обычный JSON-обработчик |
| DELETE | `/v1/session` | `{ expected_session_handle: string; device_id?: string }`; CSRF обязателен для клиентского вызова | `{ ok: boolean; session_handle: string }`; клиент требует `ok === true` и совпадение handle с отзываемой сессией |
| GET | `/v1/test/users` | Нет | `{ users: { id: string; display_name: string; workspace_id: string }[] }` |
| POST | `/v1/test/session` | `{ user_id: string }` | JSON, поля неизвестны; тестовый вход за выбранного пользователя |

Тестовые маршруты проверяются клиентом, но могут отсутствовать в production. Наличие вызова не подтверждает их доступность на сервере. Код из письма — строка, чтобы сохранить ведущие нули. При `SESSION_CONFLICT` клиент предлагает prepare/confirm recovery.

## Пользователи и профиль

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/users` | Query `q?: string`, `limit?: number`; поиск отправляет `q`, подбор участников — `limit=500` | `{ users: Colleague[] }` либо расширенные `UserCandidate[]`; поля ниже |
| PATCH | `/v1/me` | `{ status_text: string \| null }`; пустой статус превращается в `null` | `{ status_text: string \| null }` |
| PUT | `/v1/me/avatar` | Байты изображения | `{ avatar_key: string }` |
| DELETE | `/v1/me/avatar` | `{}` | JSON, поля неизвестны |
| GET | `/v1/users/{userId}/avatar` | Query `v: string` — `avatar_key` для обновления кеша | Изображение; точные MIME/заголовки неизвестны |

```ts
type Colleague = { id: string; display_name: string; avatar_key: string | null };
type UserCandidate = Colleague & {
  last_seen_at: string | null;
  online: boolean;
  is_bot?: boolean;
};
```

`GET /v1/users` используется с двумя клиентскими типами; серверный режим выдачи этих дополнительных полей неизвестен. Ограничение поля статуса в UI — 120 символов; строка поиска коллег обрезается до 100 символов.

## Чаты и участники

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/conversations` | Query `limit: number` (клиент 50), `q?: string`, `cursor?: string` | `ConversationPage` |
| POST | `/v1/conversations` | `{ title: string; member_ids: string[]; history_policy: 'last_100' }` | Как минимум `{ id: string }`, остальные поля не читаются |
| GET | `/v1/conversations/{conversationId}` | Нет | `ConversationDetail` |
| PATCH | `/v1/conversations/{conversationId}` | `{ title: string }` **или** `{ description: string }` — отдельные вызовы | JSON, поля неизвестны |
| POST | `/v1/direct/{userId}` | `{}` | Как минимум `{ id: string }`; открывает/создаёт личный чат, в том числе с собой |
| PUT | `/v1/conversations/{conversationId}/favorite` | `{ pinned: boolean }` | `{ id: string; pinned: boolean }` |
| GET | `/v1/conversations/{conversationId}/members` | Нет | `{ members: Member[] }` |
| POST | `/v1/conversations/{conversationId}/members` | `{ user_ids: string[] }` | JSON, поля неизвестны |
| DELETE | `/v1/conversations/{conversationId}/members/{userId}` | `{}` | JSON, поля неизвестны |
| PUT | `/v1/conversations/{conversationId}/members/{userId}/role` | `{ role: string }`; UI использует `admin` и `member` | JSON, поля неизвестны |
| PUT | `/v1/conversations/{conversationId}/owner` | `{ user_id: string }` | JSON, поля неизвестны |
| POST | `/v1/conversations/{conversationId}/archive` | `{}` | JSON, поля неизвестны |
| POST | `/v1/conversations/{conversationId}/unarchive` | `{}` | JSON, поля неизвестны |
| POST | `/v1/conversations/{conversationId}/leave` | `{}` | JSON, поля неизвестны; клиент обрабатывает `OWNER_REQUIRED` |
| GET | `/v1/conversations/{conversationId}/peer` | Нет | `PeerProfile`; для подсказок упоминаний читаются только `id` и `display_name` |
| GET | `/v1/conversations/{conversationId}/avatar` | Query `v: string` — ключ аватара | Изображение |
| PUT | `/v1/conversations/{conversationId}/avatar` | Байты изображения | `{ avatar_key: string }` |
| DELETE | `/v1/conversations/{conversationId}/avatar` | `{}` | JSON, поля неизвестны |
| POST | `/v1/conversations/read-all` | `{}` | JSON, поля неизвестны; отмечает доступные сообщения прочитанными |
| POST | `/v1/conversations/{conversationId}/read` | `{ seq: string }` | JSON, поля неизвестны |
| GET | `/v1/conversations/{conversationId}/read-cursors` | Нет | `{ readers: ReadCursor[] }`; тип поля в одном месте проверяется во время выполнения |

`favorite.pinned` закрепляет **чат в списке**. Закрепление **сообщения** использует `/messages/{messageId}/pin`.

Наблюдаемые роли: `owner`, `admin`, `member`; клиентские типы используют `string`, полный серверный enum неизвестен. UI разрешает часть действий владельцу/администратору и учитывает `can_moderate_messages`. Точная серверная матрица прав неизвестна. Название чата в UI — до 200 символов, описание — до 2000.

## Сообщения, поиск и события

### Чтение

| Метод | Путь | Query | Ответ |
|---|---|---|---|
| GET | `/v1/conversations/{conversationId}/messages` | `limit?: number` (клиент 100), `before?: string` (seq), `after?: string` (seq), `own_latest?: 1` | `{ messages: Message[]; snapshot_revision: string; has_more_before?: boolean; membership_epoch_id?: string }` — объединение полей, читаемых разными вызовами; режим `own_latest=1` ожидает `membership_epoch_id` |
| GET | `/v1/conversations/{conversationId}/messages/context` | `message_id: string`, `before: number`, `after: number`; клиент использует `0/0` или `30/30` | Поиск одного источника читает `{ target: Message }`; загрузка окна читает `{ messages: Message[]; snapshot_revision: string; has_more_before?: boolean }`. Это две используемые проекции одного ответа; совместное присутствие всех полей без сервера не подтверждено |
| GET | `/v1/conversations/{conversationId}/messages/by-id` | `ids: string` — ID через запятую, каждый ID URL-кодируется; клиент запрашивает максимум 100 | `{ messages: Message[]; snapshot_revision: string; membership_epoch_id: string }` |
| GET | `/v1/conversations/{conversationId}/events` | `after_revision: string`, `limit: number` (клиент 100) | `{ events: RealtimeEvent[]; next_revision: string; snapshot_revision: string }` |
| GET | `/v1/search/messages` | `q: string`, `limit: number` (клиент 50), `conversation_id?: string` | `{ results: SearchResult[] }` |
| GET | `/v1/messages/{messageId}/readers` | Нет | `{ readers: { display_name: string }[]; recipient_count?: number }` — остальные поля читателей неизвестны |
| GET | `/v1/messages/{messageId}/notification-state` | Нет | `{ notify: boolean }` |

`before`/`after` у `/messages` — последовательности сообщений, а у `/context` — количество соседей. Клиент применяет их как разные режимы; произвольные комбинации фильтров сервером не подтверждены. Поиск обрезает запрос до 200 символов. При `RESYNC_REQUIRED` клиент перечитывает историю.

### Отправка и изменение

| Метод | Путь | JSON-тело | Ответ |
|---|---|---|---|
| POST | `/v1/conversations/{conversationId}/messages` | `MessageCommand` | JSON, поля неизвестны; клиент обновляет историю отдельно |
| PATCH | `/v1/messages/{messageId}` | `{ body: string; version: number; mentions: string[]; entities: unknown[] }` | JSON, поля неизвестны |
| DELETE | `/v1/messages/{messageId}` | `{ version: number }` | JSON, поля неизвестны |
| POST | `/v1/messages/{messageId}/restore` | `{ version: number }` | Как минимум `{ snapshot_revision?: string }` |
| PATCH | `/v1/shared-rooms/{roomId}/messages/{messageId}` | `{ body: string; version: number; mentions: string[]; attempt_id: string; membership_epoch_id: string }` | JSON, поля неизвестны |
| DELETE | `/v1/shared-rooms/{roomId}/messages/{messageId}` | `{ version: number; attempt_id: string; membership_epoch_id: string }` | JSON, поля неизвестны |
| POST | `/v1/shared-rooms/{roomId}/messages/{messageId}/restore` | `{ version: number; attempt_id: string; membership_epoch_id: string }` | Как минимум `{ snapshot_revision?: string }` |
| POST | `/v1/conversations/{conversationId}/forward` | `{ message_ids: string[]; comment?: string }`; UI пересылает один ID за вызов | JSON, поля неизвестны |
| PUT | `/v1/messages/{messageId}/vote` | `{ option: number }` — индекс варианта, начиная с 0 | JSON, поля неизвестны |

```ts
type MessageCommand = {
  client_message_id: string;       // UUID конкретной отправки
  membership_epoch_id: string;    // из ConversationDetail
  body: string;
  reply_to_message_id: string | null;
  attachment_ids: string[];
  mentions: string[];             // ID упомянутых пользователей
  entities: unknown[];            // известный пример ниже
};
// Единственный entity-формат, который создаёт эта версия UI:
// { type: 'sticker', attachment_id: string }
```

Клиент отправляет только эти семь полей обычной команды. Владельцы локальной очереди (`workspace_id`, `user_id`, `local_epoch`, `quarantined`, ошибки и т. п.) в HTTP-тело не попадают. Для shared-room обычная отправка также идёт через `/conversations/{conversationId}/messages`; отдельный shared-маршрут показан для изменения/удаления/восстановления.

Пустое тело допускается клиентом при наличии вложений. Максимум обычного текста в клиенте — 100 000 Unicode-кодовых точек. Полный формат rich entities сервером не раскрыт; `body_html` — поле чтения, UI не отправляет его. Отдельного метода создания опроса в этой версии фронтенда не найдено.

### Реакции и закреплённые сообщения

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| PUT | `/v1/messages/{messageId}/reactions` | `{ emoji: string }`; для shared добавлены `attempt_id: string`, `membership_epoch_id: string` | JSON, поля неизвестны |
| DELETE | `/v1/messages/{messageId}/reactions` | То же тело | JSON, поля неизвестны |
| PUT | `/v1/messages/{messageId}/pin` | `{}`; для shared `{ attempt_id: string; membership_epoch_id: string }` | JSON, поля неизвестны |
| DELETE | `/v1/messages/{messageId}/pin` | То же тело | JSON, поля неизвестны |
| GET | `/v1/conversations/{conversationId}/pins` | Нет | `{ pins: Message[] }` |
| PUT | `/v1/conversations/{conversationId}/pins/order` | `{ attempt_id: string; membership_epoch_id: string; expected_ids: string[]; message_ids: string[] }` | JSON, поля неизвестны |

`expected_ids` — предыдущий порядок закреплений; `message_ids` — желаемый порядок. UI предлагает реакции `👍`, `👎`, `❤️`, `😠`, `😮`, `😂`; серверный перечень допустимых emoji неизвестен.

## Запланированные сообщения

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/conversations/{conversationId}/scheduled` | Нет | `{ scheduled: Scheduled[] }` |
| POST | `/v1/conversations/{conversationId}/scheduled` | `ScheduledCommand` ниже | JSON, поля неизвестны |
| PATCH | `/v1/scheduled/{scheduledId}` | `{ body: string; send_at: string }` | JSON, поля неизвестны |
| DELETE | `/v1/scheduled/{scheduledId}` | Тело не отправляется | JSON, поля неизвестны |

```ts
type ScheduledCommand = {
  client_message_id: string;
  body: string;
  reply_to_message_id: string | null;
  mentions: string[];
  attachment_ids: string[];
  entities: unknown[]; // в UI — sticker entities
  send_at: string;    // ISO UTC, Date.toISOString()
};
type Scheduled = {
  id: string;
  conversation_id: string;
  body: string;
  send_at: string;
  state: string;
  last_error: string | null;
};
```

В отличие от обычной отправки, эта версия UI не добавляет `membership_epoch_id` в ScheduledCommand. Отложенная отправка managed-файлов клиентом запрещена. Полный перечень состояний `state` неизвестен.

## Обычные вложения

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| POST | `/v1/conversations/{conversationId}/attachments/init` | `{ name: string; mime: string; size: number }`; для shared добавлены `attempt_id: string`, `membership_epoch_id: string` | `{ id: string }` |
| PUT | `/v1/attachments/{attachmentId}/content` | Байты файла | `{ mime: string; size: number }` |
| GET | `/v1/attachments/{attachmentId}/download` | Нет | Файл; MIME и Content-Disposition неизвестны |
| GET | `/v1/attachments/{attachmentId}/preview` | Нет | URL поддержан общим генератором; фактическое использование этой ветки для обычного вложения в UI не подтверждено; формат тела неизвестен |
| DELETE | `/v1/attachments/{attachmentId}` | Тело не отправляется | JSON, поля неизвестны; используется для отмены загрузки/удаления локального вложения |

Порядок: init → content → `attachment_ids` в сообщении. Размер здесь — число байт (`number`). UI указывает предел обычного вложения 50 МБ; managed-вложения используют другой протокол.

### Диагностический HEAD для медиа

После ошибки отображения обработчик вложения выполняет **HEAD на тот же `/v1/...` URL**, который был в `src`, с исходными query-параметрами. Это отдельная обнаруженная HTTP-операция: без тела запроса/ответа, результат определяется статусом. Для отображаемых обычных вложений это `/v1/attachments/{attachmentId}/download`, для managed — маршруты download/preview ниже. Общий обработчик допускает и другой `/v1/...` src, если установлен на соответствующий элемент.

Параметры fetch: cookie same-origin, `cache: 'no-store'`, `redirect: 'error'`, таймаут 8 секунд. Обрабатываемые статусы: 200 (доступен, ошибка отображения), 401 (нужен вход), 403 (нет доступа), 404 (не найден), 415 (предпросмотр не поддержан), 5xx (сервис недоступен). При 403 и отдельном bootstrap-признаке устаревшей авторизации UI также предлагает повторный вход. Это наблюдаемое поведение диагностики, не полный справочник статусов файлового API.

## Файлы в управляемом хранилище

Каждый маршрут ниже существует в **двух вариантах**:

```text
N = /v1/conversations/{roomId}
S = /v1/shared-rooms/{roomId}
R = N или S
```

Для всех операций этой группы query содержит `membership_epoch: string` — UUID текущего доступа к комнате. `R` — сокращение документа, его нельзя передавать в URL буквально. Выбор N/S определяется `kind: 'native' | 'shared'`.

### Загрузка

| Метод | Путь | Дополнительный query | Тело | Ответ |
|---|---|---|---|---|
| POST | `R/managed-uploads` | Нет | `{ reserveAttempt: string; name: string; size: string }` | `ManagedReservation` |
| PUT | `R/managed-uploads/{uploadId}/content` | `reserve_attempt: string`, `content_attempt: string` | Байты файла | `ManagedReady` |
| GET | `R/managed-uploads/{uploadId}` | `reserve_attempt: string` | Нет | Клиент типизирует как `ManagedReady`, но при незавершённой загрузке гарантированные поля неизвестны; проверяет `state === 'ready'` |
| POST | `R/managed-uploads/{uploadId}/cancel` | Нет | `{ reserveAttempt: string; cancelAttempt: string }` | `{ cancelled: true }` |

```ts
type ManagedReservation = {
  reserveAttempt: string;
  uploadId: string;
  fileId: string;
  name: string;
  size: string; // байты в десятичной строке, НЕ number
  state: string;
};
type ManagedReady = {
  uploadId: string;
  fileId: string;
  state: string;             // для подтверждения готовности 'ready'
  immutableVersion: string; // эта версия клиента требует '1'
  size: string;
  sha256: string;            // ровно 64 строчных hex-символа
};
```

Клиент сверяет ID, имя, размер и reserveAttempt ответа с исходным запросом. При потерянном результате загрузки проверяет GET-состояние, а не повторяет передачу автоматически. `uploadId`, `fileId` и ID уже привязанного вложения — разные сущности.

### Отправка и отмена сообщения с файлами

| Метод | Путь | JSON-тело | Ответ |
|---|---|---|---|
| POST | `R/managed-messages` | `ManagedMessageCommand` | JSON, поля неизвестны |
| POST | `R/managed-messages/abort` | Та же исходная `ManagedMessageCommand` | `{ state: string; sendAttempt: string; intentId: string; messageId: string }`; клиент принимает `state` только `aborted` или `committed` |

```ts
type ManagedMessageCommand = {
  sendAttempt: string;             // UUID исходной отправки
  body: string;
  replyToMessageId: string | null;
  mentions: string[];
  files: { reserveAttempt: string; uploadId: string }[];
};
```

Клиент допускает 1–10 файлов, требует уникальные uploadId и reserveAttempt, не смешивает их с обычными `attachment_ids` и sticker entities. `managed_files`, `managed_room_kind`, `managed_file_names` — локальные поля очереди: на сервер отправляется преобразованная команда выше. Abort повторяет исходные идентификаторы операции; результат `committed` означает, что отправка уже подтверждена.

### Доступ и удаление ссылки на вложение

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `R/managed-attachments/{attachmentId}/status` | Только общий query `membership_epoch` | `ChatAttachment` с `managed` |
| GET | `R/managed-attachments/{attachmentId}/download` | Тот же query | Файл |
| GET | `R/managed-attachments/{attachmentId}/preview` | Тот же query | Представление для просмотра, в UI — изображение; точный MIME неизвестен |
| DELETE | `R/managed-attachments/{attachmentId}` | Query `membership_epoch`; JSON `{ version: number }` — версия сообщения | JSON, поля неизвестны |

Читать preview/download клиент разрешает при `managed.state === 'bound'`. В состояниях `pending`/`ambiguous` он опрашивает status. Удаление здесь убирает Chat-ссылку на managed-вложение; это не вызов обычного `/v1/attachments/{id}`. Группа активируется флагом `Bootstrap.managed_files_enabled`; другой флаг `attachment_transfer_queue_enabled` также влияет на выбор протокола загрузки.

## Стикеры

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/sticker-packs` | Нет | `{ packs: StickerPack[]; telegram_import_enabled: boolean; quota?: StickerQuota }` |
| POST | `/v1/sticker-packs` | `{ id: string; name: string }`; ID генерирует клиент | JSON, поля неизвестны |
| DELETE | `/v1/sticker-packs/{packId}` | Без тела | JSON, поля неизвестны |
| PUT | `/v1/sticker-packs/{packId}/stickers/{stickerId}` | Байты изображения; stickerId генерирует клиент | JSON, поля неизвестны |
| GET | `/v1/sticker-packs/{packId}/stickers/{stickerId}` | Нет | `image/webp`, не более 262 144 байт по проверке клиента; UI получает Blob и прикрепляет его как обычный файл |
| POST | `/v1/sticker-packs/import-telegram` | `{ id: string; url: string }` | `{ id: string }` |

```ts
type StickerPack = {
  id: string;
  name: string;
  stickers: { id: string; emoji: string }[];
};
type StickerQuota = { packs: number; bytes: number; max_packs: number; max_bytes: number };
```

Общие лимиты из `shared/sticker-limits.ts`: 100 наборов; 256 × 1024² байт на библиотеку; 32 × 1024² на набор; 120 стикеров на набор; 1024² байт исходной загрузки; 256 × 1024 байт нормализованного стикера. Это отдельные ограничения библиотеки; сообщение об обычном sticker-вложении в загрузчике указывает 50 МБ.

## Задачи Todo

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/todo/personal` | Query `include_older_completed: boolean`, `cursor?: string` | `TodoPage` |
| GET | `/v1/todo/related` | Те же query; UI для этой вкладки передаёт `include_older_completed=false` | `TodoPage` |
| GET | `/v1/conversations/{conversationId}/todo` | Query `include_older_completed: boolean`, `cursor?: string` | `TodoPage` |
| GET | `/v1/todo/personal/summary` | Нет | `TodoSummary` |
| GET | `/v1/conversations/{conversationId}/todo/summary` | Нет | `TodoSummary` |
| POST | `/v1/todo/personal` | `{ body: string; client_request_id: string }` **или** `{ source_message_id: string; client_request_id: string }` | При создании из текста клиент ожидает `TodoItem`; при создании из сообщения поля ответа не читаются |
| POST | `/v1/conversations/{conversationId}/todo` | Те же два варианта плюс `membership_epoch_id: string` | Аналогично: `TodoItem` для создания из текста |
| PATCH | `/v1/todo/items/{itemId}` | `{ completed: boolean; version: number; membership_epoch_id?: string }`; epoch добавляется для conversation-задачи | `TodoItem` |

`include_older_completed` в URL — строка `true`/`false`. В `related` отображаются связанные задачи; конкретное серверное правило отбора неизвестно. Скрытие завершённой задачи в UI хранится локально; HTTP DELETE для Todo в этой копии не найден. `/todo` и `/todo | текст` — команды интерфейса, не HTTP-маршруты.

## Боты, callback и управленческие действия

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| POST | `/v1/botfather` | `{}` | `{ conversation_id: string }` |
| POST | `/v1/messages/{messageId}/callback` | `{ row: number; index: number }` — координаты кнопки, начиная с 0 | `{ query_id: string }` |
| GET | `/v1/callbacks/{queryId}` | Нет | `{ answered: boolean; text?: string; show_alert?: boolean; url?: string \| null }` |
| POST | `/v1/messages/{messageId}/hours-refresh` | `{ attemptId: string }` | `{ queryId: string }` |
| GET | `/v1/hours-refresh/{queryId}` | Нет | `{ pending: boolean; result: null \| { status: string } }` |
| POST | `/v1/messages/{messageId}/manager-picker` | `{ rowIndex: number; attemptId: string }` | `{ queryId: string }` |
| GET | `/v1/manager-picker/{queryId}` | Нет | `ManagerPickerState` ниже |
| POST | `/v1/manager-picker/select` | `{ proposalId: string; choiceId: string }` | `{ queryId: string }` — затем опрос состояния |

```ts
type ManagerPickerState = {
  status: string;
  proposalId?: string;
  options?: PickerOption[];
  manager?: PickerManager;
  code?: string;
};
```

Для hours-refresh клиент распознаёт `result.status` = `updated` или `conflict`; остальные конечные значения отображает как неудачу.

Наблюдаемые status manager-picker: `pending`, `choices`, `assigned`, `expired`; прочие значения UI считает неуспешным назначением. Определения `PickerOption` и `PickerManager` импортированы из отсутствующего в sourcemap `shared/manager-picker-contract.ts`. UI читает у option `choiceId` и передаёт option/manager в `renderManagementPerson`, который использует `name` и `avatarUrl`. Соответствие `PickerManager` типу `Manager` выглядит вероятным, но не подтверждено; полный набор полей этих двух типов неизвестен.

Кнопки таблицы дедлайнов используют общий callback `{row,index}`, а не отдельный deadline HTTP-маршрут. CallbackData бота напрямую в запросе не отправляется — сервер получает координаты кнопки. Методы регистрации ботов, отправки от имени бота и webhook Bot API в клиенте не представлены; переписка с BotFather в HTML не является доказательством отдельного HTTP-контракта.

## Карточки PM

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/messages/{messageId}/pm-task-previews/{taskId}` | Query `message_version: number` | `PmMessageSnapshot` |
| POST | `/v1/messages/{messageId}/pm-task-previews/{taskId}/refresh` | `{ messageVersion: number; expectedSnapshotRevision: string; attemptId: string }` | `PmMessageSnapshot` |
| GET | `/v1/messages/{messageId}/pm-task-previews/{taskId}/assets/{kind}` | Query `message_version: number`, `snapshot_revision: string`; kind = `project-icon` или `assignee-avatar` | Изображение |
| GET | `/v1/pm-task-previews/{taskId}/assets/{kind}` | kind = `project-icon` или `assignee-avatar` | Путь ожидается в исходных полях карточки; при показе снимка заменяется на путь с messageId/version/revision. Самостоятельный вызов старого пути клиентом не подтверждён |

Карточки активируются через `Bootstrap.pm_task_previews.enabled`. Для повторного входа используется `/v1/auth/zoan/start`. `taskId` и связанные PM ID — строки с положительными целыми значениями до 2147483647. Даты карточки (`createdAt`, `deadlineAt`) валидируются в формате ISO с `+03:00`; `fetchedAt` снимка — строго UTC `YYYY-MM-DDTHH:mm:ss.sssZ`. `snapshotRevision` — положительная десятичная строка до 9223372036854775807.

В `card.project.iconUrl` и `card.assignee.avatarUrl` исходного JSON валидатор ожидает старые task-scoped пути или `null`, а после проверки клиент переписывает их на маршруты снимка сообщения. Это преобразование клиента, не дополнительные поля ответа.

Наблюдаемые PM status.code:

```text
wait_appraisal, appraisal, noconfirm_appraisal, confirm_appraisal,
accepted, pause, info_required, worked, wait_testing,
test_in_developmed_enveronment, testing_test, noconfirm_testing,
waiting_to_live, testing, confirm_testing, complete
```

Написание `test_in_developmed_enveronment` сохранено из контракта. `clarifications` допускается при `info_required`: максимум 3 элемента, ID возрастают, `hasMore=true` требует ровно 3 элемента.

## Карточки внешнего файлового сервиса

```http
GET https://f.ostart.ru/api/v1/files/{fileId}/chat-card?accountId={accountId}&companyId={companyId}
```

| Часть | Поля |
|---|---|
| Путь | `fileId: string` — UUID файла |
| Query | `accountId: string`, `companyId: string` — `Bootstrap.files_preview_identity` |
| Тело запроса | Отсутствует |
| Успех | `{ file: FileCard }` |
| Ошибка 401 | Может содержать `{ error: string }`, **в отличие от вложенного error у Chat** |

Запрос: `credentials: 'include'`, `redirect: 'error'`, `cache: 'no-store'`, `referrerPolicy: 'no-referrer'`. Нужна отдельная сессия файлового сервиса. Клиент требует JSON Content-Type и ограничивает тело 16 384 байтами. Поля `file` и `folder` валидируются строго; дополнительные поля приводят к отказу карточки. `file.id` должен совпадать с запрошенным, `size` — неотрицательное безопасное целое, имена — непустые строки до 240 символов без управляющих символов, `modifiedAt` — строго UTC ISO с миллисекундами. HTTP 409 трактуется как несовпадение пользователя или пространства. Известные строковые коды ошибки 401: `files_session_missing`, `files_session_expired`, `files_session_rejected`.

В UI также есть восстановление доступа через страницу `https://f.ostart.ru/chat-card-window#<nonce>` и postMessage. Это браузерный обмен, не дополнительный HTTP API-метод. Ссылка `https://f.ostart.ru/?file={fileId}` — страница файла.

Форматы postMessage (origin строго `https://f.ostart.ru`, source — открытое окно, nonce — 32 случайных байта в hex):

```ts
// Окно → Chat:
{ type: 'files-card-ready'; nonce: string }
// Chat → окно:
{ type: 'files-card-request'; nonce: string; id: string; accountId: string; companyId: string }
// Окно → Chat, успех:
{ type: 'files-card-result'; nonce: string; status: 200; value: { file: FileCard } }
// Окно → Chat, отказ:
{ type: 'files-card-result'; nonce: string; status: 401 | 403 | 404 | 409 | 503 }
```

Клиент проверяет точный набор ключей этих сообщений. Таймаут окна — 20 секунд; локальная ошибка заблокированного popup — `files_window_blocked`.

## Уведомления и Push

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/notification-preferences` | Нет | `NotificationPreferences` |
| PUT | `/v1/notification-preferences` | `NotificationPreferences` | JSON, поля неизвестны |
| GET | `/v1/conversations/{conversationId}/settings` | Нет | `{ notification_mode: string; notification_mode_override?: string \| null; muted_until: string \| null }` |
| PUT | `/v1/conversations/{conversationId}/settings` | `{ notification_mode: string \| null; muted_until: string \| null }` | JSON, поля неизвестны |
| PUT | `/v1/push/subscription` | `{ device_id: string; endpoint: string; p256dh?: string; auth?: string }` | Произвольный объект `Record<string, unknown>`; полный контракт не указан. В дальнейшей логике используются `binding_id: string`, `binding_version: number` |
| DELETE | `/v1/push/subscription/{deviceId}` | Без тела | JSON, поля неизвестны |
| POST | `/v1/push/test` | `{ device_id: string }` | JSON, поля неизвестны; результат доставки проверяется отдельно через браузерное хранилище |

Режимы UI: `all`, `mentions`, `off`. Для `personal_default_mode` и chat `notification_mode` значение `null` означает наследование настройки. `quiet_start`/`quiet_end` отправляются как `HH:mm` либо `null`; timezone — IANA-имя (например `Europe/Moscow`). `email_digest_hours` ограничивается клиентом диапазоном 1–72; запасное значение UI — 4 часа. `muted_until` — ISO-дата либо `null`.

`p256dh` и `auth` берутся из `PushSubscription.toJSON().keys`, поэтому TS-вызов допускает их отсутствие; это не подтверждает возможность подписки без этих ключей на сервере. `vapid_key_id` дописывается к сохранённому binding **локально** из bootstrap; его наличие в HTTP-ответе не установлено.

Частичная схема Push payload, известная проверке подавления уведомлений:

```ts
{
  type: 'chat.message';
  conversation_id: string;
  binding_id: string;
  binding_version: number;
  // Остальные поля неизвестны: sw.js в папке отсутствует.
}
```

## Настройки пространства

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| GET | `/v1/workspace/settings` | Нет | `{ message_time_limit_enabled: boolean }` |
| PATCH | `/v1/workspace/settings` | `{ message_time_limit_enabled: boolean }` | JSON, поля неизвестны |

Интерфейс связан с `Bootstrap.user.is_workspace_admin`. Точная длительность ограничения сообщений и серверные правила полномочий здесь не раскрыты.

## Баг-репорты и экспорт

| Метод | Путь | Вход | Ответ |
|---|---|---|---|
| POST | `/v1/bug-reports` | `{ title: string; description: string; context: BugReportContext }` | `{ id: string; number: number }` |
| PUT | `/v1/bug-reports/{reportId}/screenshot` | Байты изображения | JSON, поля неизвестны |
| GET | `/v1/bug-reports` | Нет | `{ reports: { id: string; number: number; title: string; status: string; updated_at: string }[] }` |
| GET | `/v1/bug-reports/{reportId}` | Нет | `BugReportDetail` |
| POST | `/v1/exports` | `{}` | `{ id: string }` |
| GET | `/v1/exports/{exportId}` | Нет | `{ state: string; download_url: string \| null }` |
| GET | URL из `download_url` | Клиент не добавляет query/тело | Скачивание экспорта; UI задаёт имя `pm-chat-export.json`; схема содержимого и фиксированный путь загрузки неизвестны |

Пределы баг-репорта в UI: title 180, description 5000 символов; скриншот PNG/JPEG/WebP/GIF до 8 × 1024² байт. Перечень статусов баг-репорта неизвестен. У экспорта клиент явно обрабатывает `ready`, `failed`, `expired`; остальные значения считает ожиданием. Доступность экспорта отражает `Bootstrap.can_export`.

## WebSocket

### Получение билета и подключение

```http
POST /v1/realtime/ticket
Content-Type: application/json
X-CSRF-Token: <csrf_token>

{"device_id":"<deviceId>"}
```

Ответ: `{ ticket: string }`.

Подключение: `wss://chat.ostart.ru/v1/realtime?ticket=<URL-encoded ticket>`. Для HTTP-окружения клиент использует `ws://`. Срок жизни/повторное использование билета не раскрыты; клиент запрашивает новый при переподключении.

### Команды клиента

Все сообщения — JSON-строки.

```ts
// Сразу после подключения и затем каждые 15 секунд:
{ type: 'ping' }

// Подписаться на выбранный чат:
{
  type: 'subscribe';
  conversation_id: string;
  visible: boolean;
  suppress_push: boolean;
}

// Сообщить изменение активности окна/чата:
{
  type: 'visibility';
  conversation_id: string;
  visible: boolean;
  suppress_push: boolean;
}

// Пользователь печатает, UI отправляет не чаще раза в 3 секунды:
{ type: 'typing'; conversation_id: string; active: true }
```

`visible` учитывает фокус/видимость вкладки, `suppress_push` — локальную настройку подавления Push. Перед сменой чата клиент отправляет visibility прежнего чата с `visible:false`, `suppress_push:false`. Команды unsubscribe в исходниках нет.

### Сообщения сервера

Общий частичный тип — `RealtimeEvent` из раздела схем. Поля optional отражают клиентский общий тип, а не отсутствие требований у конкретного события.

| type | Используемые данные / значение |
|---|---|
| `ready` | Служебное подтверждение, другие поля не читаются |
| `pong` | Ответ на ping, другие поля не читаются |
| `typing` | `conversation_id`, `user_id`, `active` |
| `message.created` | Создано сообщение; для синхронизации нужны `conversation_id`, `revision`, `object_id` |
| `message.updated` | Изменено сообщение; аналогичные идентификаторы |
| `message.deleted` | Удалено сообщение; аналогичные идентификаторы |
| `reaction.updated` | Изменены реакции; аналогичные идентификаторы |
| `receipt.updated` | Изменён курсор чтения |
| `pin.updated` | Изменено закрепление |
| `pins.reordered` | Изменён порядок закреплений |
| `conversation.membership_changed` | Изменён доступ; при `payload.state === 'removed'` и `payload.target_user_id` текущего пользователя клиент удаляет кеш чата |

Это известные обработчикам типы, не полный серверный enum. Другие события с conversation_id/revision также могут запускать обновление. Payload события не считается полной заменой объекта: клиент читает `/events`, `/messages`, `/messages/by-id` и детали чата. WebSocket close `1008` трактуется как намеренный отказ, с задержкой переподключения 30 секунд.

## Схемы данных

Ниже перечислены все поля основных объектов, объявленные или читаемые данной версией клиента. Где тип — `unknown`/`string`, более узкий серверный контракт неизвестен. Названия типов — удобные клиентские обозначения, не JSON-поля.

### Bootstrap

```ts
type Bootstrap = {
  server_time: string;
  managed_files_enabled?: boolean;
  attachment_transfer_queue_enabled?: boolean;
  user: {
    id: string;
    workspace_id: string;
    display_name: string;
    avatar_key: string | null;
    status_text: string | null;
    email?: string | null;
    is_workspace_admin?: boolean;
  };
  csrf_token: string;
  can_export?: boolean;
  session_handle: string;
  unread: number;
  bot_analysis_notice: string;
  files_preview_identity?: { accountId: string; companyId: string } | null;
  files_requires_reauthentication?: boolean;
  pm_task_previews?: { enabled: boolean; requires_reauthentication?: boolean };
  push: { enabled: boolean; vapid_public_key: string; vapid_key_id: string };
};
```

`session_handle` идентифицирует конкретную сессию для безопасного отзыва; это не Bearer-токен. `csrf_token` используется в заголовке изменяющих запросов. `files_preview_identity` — контекст проверки пользователя/пространства для внешних файловых карточек.

### Чаты, участники и курсоры

```ts
type ConversationRow = {
  id: string;
  type: string;
  display_title: string;
  last_message_preview: string | null;
  last_message_sender_name?: string | null;
  last_message_from_self?: boolean;
  unread: number;
  mentions: number;
  notification_count?: number;
  last_message_seq: string;
  last_revision: string;
  last_read_seq?: string;
  archived_at: string | null;
  pinned: boolean;
  last_activity_at: string;
  avatar_key: string | null;
  peer_user_id?: string | null;
  peer_avatar_key?: string | null;
};
type ConversationPage = {
  conversations: ConversationRow[];
  next_cursor: string | null;
  has_more: boolean;
  notification_total?: number;
};
type ConversationDetail = {
  id: string;
  workspace_id: string;
  type: string;
  title: string | null;
  display_title?: string | null;
  description: string | null;
  avatar_key: string | null;
  shared_room?: boolean;
  own_participant_id?: string;
  can_moderate_messages?: boolean;
  owner_user_id: string | null;
  history_policy: string;
  archived_at: string | null;
  role: string;
  member_count?: number;
  peer_user_id?: string | null;
  peer_avatar_key?: string | null;
  membership_epoch_id: string;
  visible_from_seq: string;
  last_message_seq: string;
  last_revision: string;
  last_read_seq?: string;
  first_unread_seq?: string | null;
  pinned?: boolean;
};
type Member = {
  id: string;
  display_name: string;
  role: string;
  avatar_key?: string | null;
  last_seen_at?: string | null;
  online?: boolean;
  is_bot?: boolean;
};
type PeerProfile = {
  id: string;
  display_name: string;
  avatar_key: string | null;
  status_text: string | null;
  email: string | null;
  last_seen_at: string | null;
  online: boolean;
  is_bot?: boolean;
};
type ReadCursor = {
  id: string;
  display_name: string;
  avatar_key: string | null;
  last_read_seq: string;
};
```

`visible_from_seq` — граница доступной истории; `own_participant_id` используется для авторства в shared-room. `next_cursor` — непрозрачный курсор: клиент передаёт его без самостоятельного разбора. `notification_count`/`notification_total` применяются к уведомлениям, `unread` — отдельный счётчик.

### Сообщение и вложения

```ts
type Message = {
  id: string;
  conversation_id: string;
  seq: string;
  sender: { id: string; name: string } | null;
  kind: string; // UI явно различает user/system; полный enum неизвестен
  body: string;
  body_html?: string;
  entities?: unknown[];
  reply_to_message_id?: string | null;
  reply_source?: ReplySource;
  replySource?: ReplySource;
  mentions?: string[];
  mentioned?: { id: string; name: string }[];
  attachments?: ChatAttachment[];
  version: number;
  created_at: string;
  edited_at: string | null;
  deleted_at: string | null;
  reactions: { emoji: string; user_id: string }[];
  permalink: string;
  pinned?: boolean;
  poll?: Poll | null;
  keyboard?: KeyboardButton[][] | null;
  forwarded_from?: { user_id: string; name: string | null; at: string | null } | null;
  restore_until?: string | null;
  retained_native?: boolean;
  management_table?: unknown; // при успешной валидации — ManagementTable ниже
  management_assignments?: { rowIndex: number; manager: Manager }[];
  pending?: boolean;
  error?: string;
};
type ReplySource = {
  state: 'available' | 'deleted' | 'unavailable' | 'error';
  text?: string;
  author?: string;
  images?: ChatAttachment[];
};
type ChatAttachment = {
  id: string;
  name: string;
  mime: string;
  size: number;
  managed?: {
    kind: 'native' | 'shared';
    roomId: string;
    membershipEpoch: string;
    state: 'pending' | 'ambiguous' | 'bound';
  };
};
type Poll = {
  question: string;
  options: {
    text: string;
    voters: { id: string; name: string; avatar_key: string | null }[];
  }[];
};
type KeyboardButton = {
  text: string;
  callbackData?: string;
  url?: string;
  style?: 'base' | 'primary' | 'attention';
};
type SearchResult = Message & {
  conversation?: {
    id: string;
    type: string;
    display_title: string;
    archived_at: string | null;
  };
};
```

`pending`/`error` используются локальной очередью. `replySource` вычисляется клиентом и также может заполняться из `reply_source`. Наличие этих полей в TS-типе не доказывает, что сервер отправляет их с теми же именами. `management_assignments` тоже обновляется локально после назначения. Клиентское `Attachment.upload` содержит контекст незавершённой загрузки (`kind`, `roomId`, `membershipEpoch`, `reserveAttempt`, `uploadId`, `contentAttempt`, `cancelAttempt`) и не считается установленным HTTP-ответом.

`retained_native` запрещает часть изменений сообщения в UI. Восстановление показывается до `restore_until`, но точная длительность окна и серверные ограничения неизвестны.

### Событие

```ts
type RealtimeEvent = {
  object_id?: string;
  type?: string;
  conversation_id?: string;
  revision?: string;
  user_id?: string;
  active?: boolean;
  payload?: {
    object_id?: string;
    sender_user_id?: string;
    state?: string;
    target_user_id?: string;
  };
};
```

### Todo

```ts
type TodoSource = {
  conversation_id: string;
  conversation_title: string;
  created_at: string;
  sender: { id: string; name: string; avatar_key: string | null } | null;
};
type TodoItem = {
  id: string;
  scope: 'personal' | 'conversation';
  owner_user_id: string | null;
  conversation_id: string | null;
  source_conversation_id: string | null;
  source_message_id: string | null;
  conversation_title?: string | null;
  source?: TodoSource | null;
  membership_epoch_id?: string;
  read_only?: boolean;
  body: string;
  version: number;
  created_by_user_id: string;
  created_by_name: string | null;
  completed_at: string | null;
  completed_by_user_id: string | null;
  completed_by_name: string | null;
  created_at: string;
  updated_at: string;
};
type TodoSummary = { total: number; completed: number };
type TodoPage = {
  items: TodoItem[];
  next_cursor: string | null;
  has_more: boolean;
  membership_epoch_id: string | null;
  read_only: boolean;
  summary?: TodoSummary;
};
```

### Карточки PM и файлов

```ts
type PmTaskPreview = {
  schemaVersion: 1;
  id: string;
  canonicalUrl: string; // https://pm.openstart.ru/{id}
  title: string;
  project: { id: string; name: string; iconUrl: string | null };
  createdAt: string;
  deadlineAt: string | null;
  effort: null | {
    unit: 'hours';
    estimate: number | null;
    spent: number;
    remaining: number | null;
    overrun: number | null;
  };
  assignee: null | { id: string; name: string; avatarUrl: string | null };
  status?: null | { code: string; labels: { ru: string; en: string } };
  clarifications?: null | {
    items: { id: number; text: string; url: string }[];
    hasMore: boolean;
  };
};
type PmMessageSnapshot = {
  card: PmTaskPreview;
  fetchedAt: string;
  snapshotRevision: string;
};
type FileCard = {
  id: string;
  name: string;
  size: number;
  editorKind: 'doc' | 'sheet' | null;
  folder: { id: string; name: string };
  modifiedAt: string;
};
```

PM title — до 2048 кодовых точек, имя проекта/исполнителя — до 255, status labels — до 128, текст clarification — до 240. Значения часов конечные, неотрицательные, до 1 000 000 000. Если estimate задан, он > 0, `remaining = max(0, estimate - spent)`, `overrun = max(0, spent - estimate)`. При estimate=null remaining/overrun тоже null. Clarification URL имеет вид `https://pm.openstart.ru/{id}#comment-{commentId}`.

### Настройки уведомлений и баг-репорт

```ts
type NotificationPreferences = {
  enabled: boolean;
  preview: boolean;
  default_mode: string;
  personal_default_mode?: string | null;
  quiet_start: string | null;
  quiet_end: string | null;
  timezone: string;
  email_digest_enabled: boolean;
  email_digest_hours: number;
};
type BugReportContext = {
  url: string;
  user_agent: string;
  language: string;
  timezone: string;
  viewport: string; // например 1440x900
  screen: string;
  pixel_ratio: number;
  build: string | null;
  online: boolean;
  connection: string;
  conversation_id: string | null;
  conversation_type: string | null;
  startup_error: unknown; // обычно null или { at: string; error: string }
};
type BugReportDetail = {
  number: number;
  title: string;
  description: string;
  status: string;
  has_screenshot: boolean;
  created_at: string;
  events: { status: string; reply: string | null; created_at: string }[];
};
```

### Управленческие таблицы в сообщениях

`management_table` объявлен как unknown в Message, но фронтенд содержит валидатор следующих вариантов. Это вложенные данные сообщения, не отдельные HTTP-методы.

```ts
type Minutes = number | null;
type Manager = { pmUserId: number; name: string; avatarUrl: string | null };
type HoursRow = Manager & {
  previous: { workedMinutes: Minutes; expectedMinutes: Minutes };
  week: { workedMinutes: Minutes; expectedMinutes: Minutes };
  debtMinutes: Minutes;
  missingDays: Minutes; // имя условного типа сохранено; поле — количество дней
  unallocatedMinutes: Minutes;
};
type LeadRow = {
  source: { kind: 'lead' | 'task'; id: number; projectId?: number; url: string; title?: string };
  manager: Manager | null;
  action: string;
  deadlineAt: string | null;
  nextContactAt: string | null;
};
type AttendanceRow = Manager & { firstPmVisitAt: string | null };
type DeadlineIssueKind = 'no_deadline' | 'overdue' | 'testing_stale' | 'testing_age_unknown';
type DeadlineDetails = {
  projectName: string;
  title: string;
  spentMinutes: Minutes;
  estimateMinutes: Minutes;
};
type DeadlineRow = {
  source: { kind: 'task'; id: number; projectId: number; url: string };
  token: string;
  problemKey: string;
  issues: DeadlineIssueKind[];
  deadlineAt: string | null;
  testingSinceAt: string | null;
  details?: DeadlineDetails;
};
type AttendanceTable = {
  version: 1;
  kind: 'attendance';
  asOf: string;
  businessDate: string;
  timezone: 'Europe/Moscow';
  trackingStartedAt: string | null;
  rows: AttendanceRow[];
};
type DeadlineTable = {
  version: 1;
  kind: 'deadlines';
  asOf: string;
  businessDate: string;
  timezone: 'Europe/Moscow';
  totalIssues: number;
  rows: DeadlineRow[];
};
type ManagementTable = {
  version: 1;
  kind: 'hours';
  asOf: string;
  timezone: 'Europe/Moscow';
  previousWorkday: string;
  weekFrom: string;
  weekTo: string;
  trackingFrom: string;
  rows: HoursRow[];
} | {
  version: 1;
  kind: 'leads';
  asOf: string;
  rows: LeadRow[];
} | AttendanceTable | DeadlineTable;
```

## Ограничения и неизвестные части

- Контракт восстановлен статически; запросы к рабочему сайту не выполнялись, данные пользователей не изменялись.
- Для ответов, поля которых UI не читает, состав неизвестен. Не следует считать их `{ ok: true }`, `Message`, пустым JSON или `204` без дополнительной серверной документации.
- Обязательность на стороне сервера, HTTP-коды успеха, лимиты частоты, TTL билетов/сессий/OTP, полный набор ошибок и заголовков кеширования не установлены.
- В map отсутствуют тела некоторых импортируемых контрактов, включая `manager-picker-contract.ts` и `upload-limits.ts`. Отсутствие исходника отмечено, а значения лимитов файлов приведены по явным проверкам/сообщениям клиента.
- `sw.js` не сохранён: фоновые запросы Service Worker и полный Push payload могут содержать дополнительные методы/поля, не представленные здесь.
- Старые asset/preview-пути, которые лишь генерирует/валидирует код, явно помечены как таковые; они не объявлены подтверждённо доступными серверными методами.
- Не следует автоматически создавать маршруты по симметрии: например DELETE vote, GET me, DELETE Todo, загрузку скриншота GET или произвольные Bot API-методы — таких вызовов в этой копии не найдено.
- Ссылки страниц `/c/...`, permalink, страницы сервисов, `manifest.webmanifest`, статические JS/CSS/иконки и `/sw.js` не являются прикладными API-методами. Ссылка скачивания экспорта документирована как динамический URL без выдуманного пути.

## Источники проверки

Физический источник исходников: [`BotFather · Chat Ostart_files/app.js.map`](<BotFather · Chat Ostart_files/app.js.map>). Карта содержит исходный текст в `sourcesContent`; пути ниже — исходные имена из карты, а не существующие в папке `.ts`-файлы.

| Исходник в sourcemap | Что проверялось |
|---|---|
| `../../web/app.ts` | Основные HTTP-вызовы, auth/bootstrap, сообщения, чаты, участники, уведомления, Push, экспорт, баг-репорты, WebSocket |
| `../../web/conversation-pages.ts` | Пагинация чатов, избранное, детали чата и типы |
| `../../web/api-response.ts` | Разбор JSON и ошибок HTTP |
| `../../shared/message-command.ts` | Точный состав обычной HTTP-команды отправки |
| `../../web/managed-files.ts` | Managed uploads/messages, отмена, удаление ссылки |
| `../../shared/managed-attachment.ts` | Managed status/download/preview, обычные file URL |
| `../../web/sticker-picker.ts`, `../../shared/sticker-limits.ts` | Наборы стикеров, импорт, лимиты |
| `../../web/todo-list.ts`, `../../shared/todo.ts` | Todo-списки, пагинация, создание/изменение, модели |
| `../../web/hours-refresh.ts`, `../../web/deadline-actions.ts`, `../../web/manager-picker.ts` | Асинхронные бот-действия |
| `../../shared/management-table.ts` | Все варианты управленческих таблиц |
| `../../shared/pm-task-preview.ts`, `../../shared/pm-message-snapshot.ts`, `../../web/pm-task-previews.ts` | PM-снимки, поля, assets, проверки форматов |
| `../../shared/files-card.ts`, `../../web/files-cards.ts` | Внешний file chat-card API и строгая схема |
| `../../web/history-delta.ts` | Типы событий и правила синхронизации |
| `../../shared/message-length.ts`, `../../web/push-focus.ts`, `../../web/startup-failure.ts` | Лимит текста, известные Push-поля, startup_error |

Сборка: [`app.js`](<BotFather · Chat Ostart_files/app.js>); origin сайта подтверждён сохранённым [`HTML`](<BotFather · Chat Ostart.html>). Примеры схем не содержат реальные cookie, CSRF, коды входа или содержимое переписки из сохранённой страницы.
