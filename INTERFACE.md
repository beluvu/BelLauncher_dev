# Библиотека Beluvu Launcher

## Как начать

На главной странице выбери один из трёх способов запуска.

- **Обычная игра** открывает список версий. Сначала выбери загрузчик, затем версию Minecraft. Для игры без модов выбери Vanilla.
- **Своя сборка** создаёт профиль с именем, версией Minecraft и загрузчиком. По умолчанию у каждой сборки отдельные моды, настройки и миры. В общей папке они будут доступны и другим профилям с той же версией и загрузчиком.
- **Готовый модпак** открывает каталог Modrinth. Можно искать по всему каталогу или ограничить поиск активной версией и загрузчиком. Перед установкой проверь выбранный выпуск. Установленный модпак становится активным.

Кнопка **Играть** запускает сборку из верхней части окна. Чтобы сменить её, нажми на строку в библиотеке. Звезда закрепляет сборку в начале списка. Избранное хранится в `settings.json`.

## Управление

В меню **⋯** своей сборки можно изменить имя, версию, загрузчик, объём памяти и параметры Java. При смене версии проверь совместимость модов. Дубликат копирует моды, включая отключённые, конфигурацию, ресурспаки и шейдеры. Миры остаются только у оригинала.

Круговая стрелка у модпака проверяет обновления. Перед заменой лаунчер покажет номера обоих выпусков. Для загрузки нужно свободное место под новые файлы. Если загрузка прервётся, лаунчер сохранит старые файлы. При ошибке замены он попытается вернуть их из временной папки. Параметры, поставляемые автором модпака, могут измениться. Важные миры и собственные настройки стоит сохранять отдельно.

Удаление изолированной сборки или модпака удаляет также её миры. Для общей папки удаляется только запись в библиотеке.

## Проверка

Открой `preview/index.html` для локального предпросмотра с демонстрационными данными. Изменения в нём действуют до перезагрузки страницы. Установка реальных модпаков и запуск игры доступны в приложении.

Для проверки библиотеки из корня проекта выполни `python -m unittest test.test_library test.test_custom_installs test.test_modrinth_paging test.test_launch_flags test.test_offline`.

Компактная версия для Windows работает через WebView2. Имя исполняемого файла — `BeluvuLauncher.exe`. Сохрани рядом папку `_internal`. При использовании Qt из исходников необходимы PyQt6, QtWebEngine и QtPy. В этой версии отключены кейсы и их случайное начисление.

## Панорама

Файл [web/assets/lake.png](web/assets/lake.png) создан встроенным ImageGen. Предпросмотр использует копию [preview/assets/lake.png](preview/assets/lake.png).

### Запрос для ImageGen

> Ultrawide 3.7:1 landscape banner, original detailed voxel art at twilight. A tiny cozy wooden alpine cabin with glowing amber windows on a stepped island, tall cubic pine trees on the right, a reflective blue lake, distant layered violet mountains and a warm peach sunset with a small bright square sun at 62% width. Rich indigo shadows, luminous pink edges on blocky clouds, soft atmospheric lighting, crisp square textures. Place cabin at 78% width and 52% height. Keep all important elements inside the central horizontal third for a very wide crop. Left third dark, quiet forest silhouettes for later UI overlay. Full bleed illustration only, no text, logos, characters, borders or UI.
