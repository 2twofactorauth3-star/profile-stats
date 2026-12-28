LANGS = ("en", "ru", "ar", "es", "zh", "fr")
FILES = {"README.md" if lang == "en" else f"README_{lang.upper()}.md": lang for lang in LANGS}
WORDS = {}


def labels(key, text):
    WORDS[key] = dict(zip(LANGS, text.split("|"), strict=True))


def word(lang, key):
    return WORDS[key][lang]


def number(value, lang):
    return f"{value:,}".replace(",", {"ru": "\u202f", "fr": "\u202f", "es": "\u202f"}.get(lang, ","))


def display_date(day, lang):
    formats = {"ru": "%d.%m.%Y", "zh": "%Y年%m月%d日", "en": "%d %b %Y"}
    return day.strftime(formats.get(lang, "%d/%m/%Y"))


def filename(lang):
    return {"en": "downloads.png", "ar": "downloads-intl.png", "zh": "downloads-intl.png"}.get(
        lang, f"downloads-{lang}.png"
    )


CHARTS = sorted({filename(lang) for lang in LANGS}) + ["releases.png"]

labels("titles", "Latest ratings|Последние оценки|أحدث التقييمات|Últimas valoraciones|最新评分|Derniers avis")
labels("more", "Read in full|Читать полностью|قراءة النص كاملًا|Leer más|阅读全文|Lire la suite")
labels("columns", "Date,Project,Version,Platform|Дата,Проект,Версия,Площадка|التاريخ,المشروع,الإصدار,المنصة|Fecha,Proyecto,Versión,Plataforma|日期,项目,版本,平台|Date,Projet,Version,Plateforme")
labels("downloads", "downloads|скачиваний|تنزيلات|descargas|次下载|téléchargements")
labels("resources", "Published resources|Опубликовано ресурсов|الموارد المنشورة|Recursos publicados|已发布资源|Ressources publiées")
labels("reviews", "Reviews|Отзывы|المراجعات|Reseñas|评论|Avis")
labels("ratings", "Ratings|Оценки|التقييمات|Valoraciones|评分次数|Notes")
labels("alt", "Total downloads over 30 days|Скачивания за 30 дней|إجمالي التنزيلات خلال 30 يومًا|Descargas en 30 días|近 30 天下载量|Téléchargements sur 30 jours")
labels("tracked", "DAYS TRACKED|ДНЕЙ С ДАННЫМИ|أيام الرصد|DÍAS CON DATOS|统计天数|JOURS SUIVIS")
labels("flat", "No change|Без изменений|لا تغيير|Sin cambios|无变化|Aucun changement")
labels("delta", "in this period|за период|خلال الفترة|en el período|本期|sur la période")
labels("notes", "Resources with the same name count once. Ratings and reviews come from both Spigot sites. Reviews appear in their original language.|Одноимённые ресурсы считаются один раз. Оценки и отзывы взяты с обеих площадок Spigot. Текст отзывов сохранён в оригинале.|تُحسب الموارد التي تحمل الاسم نفسه مرة واحدة. التقييمات والمراجعات من موقعي Spigot، وتُعرض المراجعات بلغتها الأصلية.|Los recursos con el mismo nombre se cuentan una sola vez. Las reseñas y valoraciones proceden de ambos sitios de Spigot. Las reseñas se muestran en su idioma original.|同名资源只统计一次。评分和评论来自两个 Spigot 平台，评论保留原文。|Les ressources du même nom sont comptées une seule fois. Les notes et avis proviennent des deux sites Spigot. Les avis sont dans leur langue d’origine.")
labels("stale", "Last complete reading|Последний полный замер|آخر إحصاء كامل|Última medición completa|上次完整统计|Dernier relevé complet")
labels("activity", "Release activity · 30 days|Активность релизов · 30 дней|نشاط الإصدارات خلال 30 يومًا|Actividad de lanzamientos · 30 días|近 30 天发布动态|Activité des 30 derniers jours")
labels("versions", "Releases|Релизы|الإصدارات|Lanzamientos|发布版本|Versions publiées")
labels("projects", "Projects|Проекты|المشاريع|Proyectos|项目|Projets")
labels("active", "Release days|Дней с релизами|أيام النشر|Días con lanzamientos|发布天数|Jours de publication")
labels("views", "Public views|Публичные просмотры|المشاهدات العامة|Vistas públicas|公开浏览量|Vues publiques")
labels("posts", "Posts|Публикации|المنشورات|Publicaciones|帖子|Publications")
labels("followers", "Subscribers|Подписчики|المشتركون|Suscriptores|订阅者|Abonnés")
labels("average", "Average per post|В среднем на пост|المتوسط لكل منشور|Promedio por publicación|平均每篇|Moyenne par publication")
labels("top", "Most viewed post|Самый популярный пост|المنشور الأكثر مشاهدة|Publicación más vista|浏览量最高的帖子|Publication la plus vue")
labels("profile", "Profile views|Просмотры профиля|مشاهدات الملف الشخصي|Visitas al perfil|个人主页浏览量|Vues du profil")
labels("links", "Project follows|Подписки на проекты|متابعات المشاريع|Seguimientos de proyectos|项目关注数|Abonnements aux projets")
labels("stars", "Stars|Звёзды|النجوم|Estrellas|星标|Étoiles")
labels("details", "Telegram post views and SpigotMC.ru resource views only. Telegram rounds counts. Repeat views are included.|Сумма просмотров постов Telegram и страниц ресурсов SpigotMC.ru. Telegram округляет значения. Повторные просмотры учитываются.|المجموع يشمل مشاهدات منشورات Telegram وصفحات الموارد على SpigotMC.ru فقط. يقرّب Telegram الأعداد، وتشمل المشاهدات الزيارات المتكررة.|Solo se suman las vistas de publicaciones de Telegram y recursos de SpigotMC.ru. Telegram redondea las cifras. Se incluyen visitas repetidas.|仅统计 Telegram 帖子和 SpigotMC.ru 资源页面的浏览量。Telegram 的数据为约数，包含重复浏览。|Total des vues des publications Telegram et des pages de ressources SpigotMC.ru. Telegram arrondit les chiffres. Les visites répétées sont incluses.")
labels("pages", "Resource pages|Страницы ресурсов|صفحات الموارد|Páginas de recursos|资源页面|Pages de ressources")
labels("published", "Listings|Публикации ресурсов|الإدراجات|Fichas publicadas|上架次数|Fiches publiées")

labels("recap", "Year in review|Итоги по годам|حصاد السنوات|Resumen anual|年度回顾|Bilan annuel")
labels("all", "All time|За всё время|كل الفترات|Todo el período|全部时间|Depuis le début")
labels("contributions", "GitHub contributions|Вклады на GitHub|مساهمات GitHub|Contribuciones en GitHub|GitHub 贡献|Contributions GitHub")
labels("post_count", "Telegram posts|Посты Telegram|منشورات Telegram|Publicaciones en Telegram|Telegram 帖子|Publications Telegram")
labels("post_views", "Views to date on these posts|Просмотры этих постов на сегодня|مشاهدات هذه المنشورات حتى اليوم|Vistas acumuladas de estas publicaciones|这些帖子的累计浏览量|Vues cumulées de ces publications")
labels("new", "First releases|Новые проекты|مشاريع جديدة|Proyectos nuevos|新项目|Nouveaux projets")
labels("leader", "Most releases|Больше всего релизов|أكثر المشاريع إصدارًا|Más lanzamientos|发布次数最多|Le plus de versions")
labels("delta_year", "Download growth|Прирост скачиваний|زيادة التنزيلات|Aumento de descargas|下载量增长|Hausse des téléchargements")
labels("future", "Tracking starts on 1 January|Сбор начнётся 1 января|يبدأ الرصد في 1 يناير|El seguimiento empieza el 1 de enero|将于 1 月 1 日开始统计|Le suivi commencera le 1er janvier")
labels("chart_month", "Monthly activity|Активность по месяцам|النشاط الشهري|Actividad mensual|每月活动|Activité mensuelle")
labels("gitdays", "Active days on GitHub|Дней активности на GitHub|أيام النشاط على GitHub|Días de actividad en GitHub|GitHub 活跃天数|Jours d’activité sur GitHub")
