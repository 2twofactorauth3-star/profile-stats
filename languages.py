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


labels("titles", "Latest ratings|Последние оценки|أحدث التقييمات|Últimas valoraciones|最新评分|Derniers avis")
labels("more", "Read in full|Читать полностью|قراءة النص كاملًا|Leer más|阅读全文|Lire la suite")
labels("columns", "Date,Project,Version,Platform|Дата,Проект,Версия,Площадка|التاريخ,المشروع,الإصدار,المنصة|Fecha,Proyecto,Versión,Plataforma|日期,项目,版本,平台|Date,Projet,Version,Plateforme")
labels("reviews", "Reviews|Отзывы|المراجعات|Reseñas|评论|Avis")
labels("ratings", "Ratings|Оценки|التقييمات|Valoraciones|评分次数|Notes")
labels("stale", "Last complete reading|Последний полный замер|آخر إحصاء كامل|Última medición completa|上次完整统计|Dernier relevé complet")
labels("versions", "Releases|Релизы|الإصدارات|Lanzamientos|发布版本|Versions publiées")
labels("projects", "Projects|Проекты|المشاريع|Proyectos|项目|Projets")
labels("active", "Release days|Дней с релизами|أيام النشر|Días con lanzamientos|发布天数|Jours de publication")
labels("posts", "Posts|Публикации|المنشورات|Publicaciones|帖子|Publications")
labels("followers", "Subscribers|Подписчики|المشتركون|Suscriptores|订阅者|Abonnés")
labels("top", "Most viewed post|Самый популярный пост|المنشور الأكثر مشاهدة|Publicación más vista|浏览量最高的帖子|Publication la plus vue")
labels("profile", "Profile views|Просмотры профиля|مشاهدات الملف الشخصي|Visitas al perfil|个人主页浏览量|Vues du profil")
labels("pages", "Resource pages|Страницы ресурсов|صفحات الموارد|Páginas de recursos|资源页面|Pages de ressources")

labels("all", "All time|За всё время|كل الفترات|Todo el período|全部时间|Depuis le début")
labels("contributions", "GitHub contributions|Активность GitHub|مساهمات GitHub|Contribuciones en GitHub|GitHub 贡献|Contributions GitHub")
labels("post_count", "Telegram posts|Посты Telegram|منشورات Telegram|Publicaciones en Telegram|Telegram 帖子|Publications Telegram")
labels("new", "First releases|Новые проекты|مشاريع جديدة|Proyectos nuevos|新项目|Nouveaux projets")
labels("leader", "Most releases|Больше всего релизов|أكثر المشاريع إصدارًا|Más lanzamientos|发布次数最多|Le plus de versions")

labels("volume", "Downloads|Скачивания|التنزيلات|Descargas|下载量|Téléchargements")
labels("recent", "Releases · 30 days|Релизы · 30 дней|الإصدارات · 30 يومًا|Versiones · 30 días|近 30 天发布|Versions · 30 jours")
labels("rating", "Plugin rating|Рейтинг плагинов|تقييم الإضافات|Valoración de plugins|插件评分|Note des plugins")
labels("audience", "Estimated views|Просмотры · оценка|المشاهدات التقديرية|Vistas estimadas|预估浏览量|Vues estimées")
labels("counters", "Public counters|Счётчики площадок|عدادات المنصات|Contadores públicos|平台数据|Compteurs publics")
labels("modeled", "From downloads|По скачиваниям|حسب التنزيلات|Por descargas|按下载量|Selon les téléchargements")
labels("readership", "Views by post month|Просмотры постов|المشاهدات حسب شهر النشر|Vistas por mes de publicación|按发帖月份统计浏览量|Vues par mois de publication")
labels("high", "Peak|Пик|الذروة|Pico|峰值|Pic")
labels("items", "Resources|Ресурсы|الموارد|Recursos|资源|Ressources")
labels("avg", "Per post|На пост|لكل منشور|Por publicación|每篇|Par publication")
labels("growth", "Downloads|Скачивания|التنزيلات|Descargas|下载量|Téléchargements")
labels("days", "Days|Дней|أيام|Días|天|Jours")
