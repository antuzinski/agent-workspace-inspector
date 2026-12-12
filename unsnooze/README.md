# Unsnooze для Windows

Когда Codex Desktop останавливает задачу из-за лимита, монитор ждёт восстановления квоты и отправляет команду продолжить в тот же чат. Задача может возобновиться, пока вас нет за компьютером. Если вы продолжили её сами или отменили, монитор пропустит отправку.

Версия на базе [Unsnooze 1.19.0](https://github.com/saaranshM/unsnooze) с отдельным монитором лимитов. [Лицензия MIT](LICENSE).

## Установка

Установите [Git](https://git-scm.com/downloads/win), [Node.js](https://nodejs.org/) версии 22 или новее с npm и войдите в Codex Desktop. В PowerShell выполните

~~~powershell
git clone https://github.com/antuzinski/agent-workspace-inspector.git
cd agent-workspace-inspector/unsnooze
npm.cmd ci
~~~

Если репозиторий уже скачан, откройте его папку unsnooze и выполните последнюю команду. Все команды ниже запускайте из этой папки.

## Автозапуск Codex

~~~powershell
powershell.exe -NoProfile -File .\startup.ps1 -Client codex
Start-Process -WindowStyle Hidden -FilePath (Join-Path ([Environment]::GetFolderPath('Startup')) 'Unsnooze Codex.lnk')
~~~

Первая команда создаёт или обновляет ярлык для текущего пользователя Windows. Вторая запускает его сразу. При следующих входах в Windows монитор запустится в фоне. Если перенесёте папку, создайте ярлык заново. Держите Codex открытым.

## Проверка

~~~powershell
node bin/watch-limits.js codex status
~~~

При работающем процессе running равен true. Через 30–60 секунд повторите команду. Время последнего опроса lastScan в UTC должно обновиться. Пустой список sessions означает, что записей об остановках пока нет. Если опрос остановился, проверьте приложение и журнал.

~~~powershell
Get-Content "$env:USERPROFILE\.unsnooze\limits-codex\unsnooze.log" -Tail 10
~~~

Монитор видит закреплённые и десять последних локальных чатов, а также ранее замеченные активные ходы. При первом запуске учитывает ошибки за последние пять минут. После ошибки проверяет обе квоты и сверяет последний ход с исходным. При потере подтверждения ждёт появления нового хода, чтобы избежать дубля. В тестах сброс квоты и отправка команды моделируются.

## Claude Code

Установите Claude Code и войдите в аккаунт. Запустите монитор до остановки задачи.

~~~powershell
powershell.exe -NoProfile -File .\startup.ps1 -Client claude
Start-Process -WindowStyle Hidden -FilePath (Join-Path ([Environment]::GetFolderPath('Startup')) 'Unsnooze Claude.lnk')
node bin/watch-limits.js claude status
~~~

Монитор читает новые ошибки rate_limit из журналов Claude Code. Время повтора берёт из сообщения сервиса, при отсутствии даты использует задержку Unsnooze. Для продолжения запускает claude --print --resume с ID сессии. Проверены распознавание ошибки и формирование команды. Фактическое продолжение после сброса квоты ещё предстоит проверить.

## Остановка и отключение автозапуска

~~~powershell
node bin/watch-limits.js codex stop
powershell.exe -NoProfile -File .\startup.ps1 -Client codex -Remove
~~~

Первая команда остановит монитор при ближайшей проверке. Вторая удалит ярлык. Для Claude замените codex на claude. Уже отправленные задания продолжат выполняться.

Для разового запуска без ярлыка выполните в открытом терминале `node bin/watch-limits.js codex` или `node bin/watch-limits.js claude`. Используйте один монитор на клиент. Одновременный запуск общего демона Unsnooze может привести к повторной отправке.

Для проверки кода выполните `npm.cmd test`.
