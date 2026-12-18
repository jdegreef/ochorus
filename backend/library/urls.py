from django.urls import path

from .time_fit import TimeFitView
from .views import (
    ArticleDetailView,
    ArticleListView,
    AudienceLanguagesView,
    AudienceShelfView,
    AuthorDetailView,
    AuthorEraPresenceView,
    AuthorListView,
    BibleLinksView,
    BookDetailView,
    BookEpubView,
    BookGuideView,
    BookListView,
    BookStoryStartsView,
    ChapterBatchView,
    ChapterCatenaView,
    ChapterDetailView,
    DailyReadingView,
    DailyShelfView,
    HubListView,
    LanguageListView,
    OriginalsView,
    PlanDetailView,
    PlanListView,
    PopularSearchesView,
    QuoteAuthorsView,
    QuoteAuthorTopicView,
    QuoteContextView,
    QuoteFeaturedView,
    QuoteGameView,
    QuotePageView,
    QuoteResolveView,
    QuoteTopicDetailView,
    QuoteTopicPagesView,
    QuoteTopicsView,
    ScriptureBookView,
    ScriptureGraphView,
    ScripturePagesView,
    ScriptureView,
    SearchClickView,
    SearchCompleteView,
    SearchView,
    SeriesDetailView,
    SeriesListView,
    SermonDetailView,
    SermonListView,
    TopicDetailView,
    TopicListView,
    WordPassagesView,
)

urlpatterns = [
    path("authors/", AuthorListView.as_view(), name="author-list"),
    path("authors/eras/", AuthorEraPresenceView.as_view(), name="author-era-presence"),
    path("authors/<slug:slug>/", AuthorDetailView.as_view(), name="author-detail"),
    path("originals/", OriginalsView.as_view(), name="originals"),
    path("books/", BookListView.as_view(), name="book-list"),
    # Before books/<slug>/ so "story-starts" is never read as a book slug.
    path("books/story-starts/", BookStoryStartsView.as_view(), name="book-story-starts"),
    path("sermons/", SermonListView.as_view(), name="sermon-list"),
    path("languages/", LanguageListView.as_view(), name="language-list"),
    path("search/", SearchView.as_view(), name="search"),
    path("search/complete/", SearchCompleteView.as_view(), name="search-complete"),
    path("popular-searches/", PopularSearchesView.as_view(), name="popular-searches"),
    path("search-click/", SearchClickView.as_view(), name="search-click"),
    path("quotes/", QuoteAuthorsView.as_view(), name="quote-authors"),
    # Before quotes/<author>/ so "resolve" is never read as an author slug. The
    # reader's saved-quotes shelf POSTs its stored slugs here.
    path("quotes/resolve/", QuoteResolveView.as_view(), name="quote-resolve"),
    # The index's featured pool, and one quote's source paragraph. Both before
    # quotes/<author>/ (and its three-segment topic page) for the same reason.
    path("quotes/featured/", QuoteFeaturedView.as_view(), name="quote-featured"),
    path("quotes/context/<slug:quote>/", QuoteContextView.as_view(), name="quote-context"),
    # The daily "Whose words?" puzzle, by the reader's own date (YYYY-MM-DD).
    # Before quotes/<author>/<topic>/, which "game/<date>" would otherwise match.
    path("quotes/game/<str:date>/", QuoteGameView.as_view(), name="quote-game"),
    # The theme vocabulary lives under its own prefix so a theme slug can never
    # be mistaken for an author under quotes/<author>/. "pages" before <topic>,
    # like scripture/pages/ — it is one segment, they are the build's page list.
    path("quote-topics/", QuoteTopicsView.as_view(), name="quote-topic-list"),
    path("quote-topics/pages/", QuoteTopicPagesView.as_view(), name="quote-topic-pages"),
    path("quote-topics/<slug:topic>/", QuoteTopicDetailView.as_view(), name="quote-topic-detail"),
    path("quotes/<slug:author>/", QuotePageView.as_view(), name="quote-page"),
    # Three segments, so it cannot collide with the two-segment author page.
    path(
        "quotes/<slug:author>/<slug:topic>/",
        QuoteAuthorTopicView.as_view(),
        name="quote-author-topic",
    ),
    # Example passages for a /glossary/<term>/ page.
    path("words/<str:word>/passages/", WordPassagesView.as_view(), name="word-passages"),
    path("scripture/", ScriptureView.as_view(), name="scripture"),
    # BEFORE scripture/<slug:book>/: that pattern is one segment too, so
    # "pages" would otherwise be read as a book of the Bible (and 404).
    path("scripture/pages/", ScripturePagesView.as_view(), name="scripture-pages"),
    path("bible/links/", BibleLinksView.as_view(), name="bible-links"),
    path("scripture/<slug:book>/", ScriptureBookView.as_view(), name="scripture-book"),
    path(
        "scripture/<slug:book>/<int:chapter>/",
        ScriptureGraphView.as_view(),
        name="scripture-chapter",
    ),
    path(
        "scripture/<slug:book>/<int:chapter>/<int:verse>/",
        ScriptureGraphView.as_view(),
        name="scripture-verse",
    ),
    path("plans/", PlanListView.as_view(), name="plan-list"),
    path("plans/<slug:slug>/", PlanDetailView.as_view(), name="plan-detail"),
    path("series/", SeriesListView.as_view(), name="series-list"),
    path("audiences/", AudienceLanguagesView.as_view(), name="audience-languages"),
    path("audiences/<str:audience>/", AudienceShelfView.as_view(), name="audience-shelf"),
    path("series/<slug:slug>/", SeriesDetailView.as_view(), name="series-detail"),
    path("hubs/", HubListView.as_view(), name="hub-list"),
    path("topics/", TopicListView.as_view(), name="topic-list"),
    path("topics/<slug:slug>/", TopicDetailView.as_view(), name="topic-detail"),
    path("articles/", ArticleListView.as_view(), name="article-list"),
    path("articles/<slug:slug>/", ArticleDetailView.as_view(), name="article-detail"),
    path("books/<slug:slug>/", BookDetailView.as_view(), name="book-detail"),
    path("books/<slug:slug>/guide/", BookGuideView.as_view(), name="book-guide"),
    path(
        "books/<slug:slug>/daily/<str:date>/",
        DailyReadingView.as_view(),
        name="book-daily",
    ),
    path("daily/<str:date>/", DailyShelfView.as_view(), name="daily-shelf"),
    path("fit/", TimeFitView.as_view(), name="time-fit"),
    path(
        "books/<slug:slug>/download.epub",
        BookEpubView.as_view(),
        name="book-epub",
    ),
    path("sermons/<slug:slug>/", SermonDetailView.as_view(), name="sermon-detail"),
    path(
        "books/<slug:slug>/chapters/",
        ChapterBatchView.as_view(),
        name="chapter-batch",
    ),
    path(
        "books/<slug:slug>/chapters/<int:order>/",
        ChapterDetailView.as_view(),
        name="chapter-detail",
    ),
    # A Bible chapter's catena, verse by verse (library/catena).
    path(
        "books/<slug:slug>/chapters/<int:order>/catena/",
        ChapterCatenaView.as_view(),
        name="chapter-catena",
    ),
]
