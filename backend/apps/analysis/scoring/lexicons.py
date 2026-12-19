"""Fixed word lists and patterns. Every rule reads these; none are learned or sent anywhere."""

from __future__ import annotations

import re

ACTION_VERBS = frozenset(
    """
    accelerated achieved administered advised analysed analyzed architected assembled audited
    automated built calculated cataloged cleaned coached collaborated compiled completed
    configured conducted consolidated constructed contributed controlled converted coordinated
    created cut debugged defined delegated delivered deployed designed developed diagnosed
    directed documented drafted drove edited enabled engineered enhanced established evaluated
    executed expanded facilitated forecasted founded generated grew guided identified implemented
    improved increased initiated installed integrated introduced investigated launched led
    lowered maintained managed mapped mentored migrated modernized monitored negotiated
    operated optimized orchestrated organized oversaw owned performed piloted planned produced
    programmed proposed published rebuilt recruited reduced refactored reengineered researched
    resolved restructured saved scaled secured shipped simplified spearheaded streamlined
    supervised taught tested trained transformed trimmed tuned upgraded validated wrote
    build create design develop implement improve increase lead manage optimize reduce deliver
    ship analyze automate mentor coordinate collaborate
    """.split()
)

OUTCOME_VERBS = frozenset(
    """
    accelerated achieved boosted cut cutting cuts decreased delivered delivering doubled drove
    driving exceeded generated grew growing improved improving improves increased increasing
    increases lowered lowering raised raising reduced reducing reduces saved saving saves won
    winning
    """.split()
)

STOPWORDS = frozenset(
    """
    a about above across after again against all also am an and any are as at be because been
    before being below between both but by can could did do does doing down during each few for
    from further had has have having he her here hers herself him himself his how i if in into
    is it its itself just me more most my myself no nor not now of off on once only or other our
    ours out over own same she should so some such than that the their theirs them themselves
    then there these they this those through to too under until up very was we were what when
    where which while who whom why will with would you your yours yourself able across within
    using use used work worked working role roles team teams experience experienced responsible
    responsibilities year years month months day days etc new good strong skilled skills
    """.split()
)

VAGUE_PATTERN = re.compile(
    r"\b(responsible for|worked on|helped with|helped to|assisted (?:with|in)|various|"
    r"many|several|etc|hard[- ]working|team player|detail[- ]oriented|passionate|"
    r"go-getter|duties included|tasks included|other duties)\b",
    re.IGNORECASE,
)

MONTH_NAME_DATE = re.compile(
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+"
    r"(?:\d{1,2},?\s+)?(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
NUMERIC_DATE = re.compile(
    r"\b(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}\b|\b(?:19|20)\d{2}-(?:0[1-9]|1[0-2])\b"
)
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_MONTH = r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+)?"
YEAR_RANGE = re.compile(
    rf"\b{_MONTH}((?:19|20)\d{{2}})\s*(?:-|\u2013|\u2014|to)\s*{_MONTH}((?:19|20)\d{{2}}|present|current|now|today)\b",
    re.IGNORECASE,
)
BULLET_MARKER = re.compile(r"^\s*(?P<marker>[-*\u2022\u25aa\u25e6\u25cf\u00b7\u2013]|\d+[.)])\s+")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w/])\+?\d[\d\s().-]{7,}\d(?![\w/])")
PROFILE_LINK = re.compile(r"(?:https?://|www\.)\S+|\b(?:linkedin|github)\.com/\S+", re.IGNORECASE)
DEGREE = re.compile(
    r"\b(bachelor|master|b\.?\s?sc|b\.?\s?s|b\.?\s?a|b\.?\s?tech|m\.?\s?tech|m\.?\s?sc|"
    r"m\.?\s?s|mba|ph\.?\s?d|doctorate|diploma|associate|certificate|high school)\b",
    re.IGNORECASE,
)
DOUBLED_WORD = re.compile(r"\b([A-Za-z]+)\s+\1\b", re.IGNORECASE)
SPACE_BEFORE_PUNCT = re.compile(r"\S\s[,.;:](?=\s|$)")
DOUBLE_SPACE_BETWEEN_WORDS = re.compile(r"\S  +\S")
FIRST_PERSON = re.compile(r"\bI\b|\b(?:my|me)\b", re.IGNORECASE)
WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#.'\u2019-]*")
TOKEN = re.compile(r"[a-z][a-z0-9+#]+")
