# Подготовка к экзаменам

- [`machine-learning`](machine-learning/) — машинное обучение
- [`databases`](databases/) — базы данных
- [`cryptography`](cryptography/) — основы криптографии

## Сборка

Требуется TeX Live с XeLaTeX, TikZ/PGF и шрифтами Liberation Serif, Liberation Sans и DejaVu Sans Mono. В каталоге нужного предмета выполните:

```sh
xelatex -halt-on-error main.tex
xelatex -halt-on-error main.tex
```

Для МЛ без рисунков:

```sh
xelatex -halt-on-error -jobname=main-text '\def\mltextonly{1}\input{main.tex}'
xelatex -halt-on-error -jobname=main-text '\def\mltextonly{1}\input{main.tex}'
```
