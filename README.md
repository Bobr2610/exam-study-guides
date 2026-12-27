# Подготовка к экзаменам

- [`machine-learning`](machine-learning/) — машинное обучение
- [`databases`](databases/) — базы данных
- [`cryptography`](cryptography/) — основы криптографии

## Сборка

Требуется MiKTeX или TeX Live с XeLaTeX и TikZ/PGF. Шрифты входят в `fonts/`; устанавливать их в систему не нужно. В Windows включите автоматическую установку недостающих пакетов в MiKTeX Console.

В PowerShell или CMD откройте каталог нужного предмета и выполните:

```powershell
cmd /c "xelatex -halt-on-error main.tex && xelatex -halt-on-error main.tex && xelatex -halt-on-error main.tex"
```

Три прохода выполняются одной командой, без Perl; последний стабилизирует номера страниц в оглавлении. Результат — `main.pdf`.
