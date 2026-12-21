import re
import unicodedata


VALUE_PATTERN = re.compile(
    r"\b\d[\d\s.,]*(?:\s?%|\s?(?:dh|mad|dirhams?|jours?|mois|ans?|années?))",
    re.IGNORECASE,
)
DATE_PATTERN = re.compile(
    r"\b(?:19|20)\d{2}\b|\b\d{1,2}\s+"
    r"(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|"
    r"octobre|novembre|décembre)\s+\d{4}\b",
    re.IGNORECASE,
)
ARTICLE_PATTERN = re.compile(
    r"\b(?:article|art\.?)\s*(?:n[°ºo]\s*)?\d+[a-z]?\b",
    re.IGNORECASE,
)
CONDITION_PATTERN = re.compile(
    r"\b(?:if|unless|provided that|subject to|except|must|may not|requires|"
    r"si|sauf|sous réserve|à condition|à l'exception|"
    r"à l'exclusion|lorsque|dans le cas|toutefois|néanmoins|"
    r"exonér(?:é|ée|és|ées|ation)|ne peut|doit|obligation)\b",
    re.IGNORECASE,
)
SENTENCE_PATTERN = re.compile(r"(?<=[.!?;])\s+(?=[A-ZÀ-ÖØ-Þ0-9])")
DOCUMENT_PREFIX = re.compile(r"^\[?[^\]\n]+?\s*-\s*page\s+\d+\]?\s*", re.IGNORECASE)
FRENCH_MARKERS = {
    "abattement", "assiette", "assujetti", "comment", "conditions",
    "cotisation", "delai", "dans", "exoneration", "imposable", "impot",
    "pour", "quel", "quelle", "quelles", "quels", "sont", "taux",
}
def _normalize(text):
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _sentences(text):
    cleaned = re.sub(r"\s+", " ", DOCUMENT_PREFIX.sub("", text)).strip()
    return [part.strip() for part in SENTENCE_PATTERN.split(cleaned) if part.strip()]


def _citation(source, page):
    return f"({source}, p. {page})"


def _unique_facts(hits, pattern, limit=4):
    facts = []
    seen = set()
    for text, source, page, _ in hits:
        for sentence in _sentences(text):
            if not pattern.search(sentence):
                continue
            key = _normalize(sentence)
            if key in seen:
                continue
            seen.add(key)
            facts.append(f"- {sentence} {_citation(source, page)}")
            if len(facts) >= limit:
                return facts
    return facts


def analyze_documents(
    question,
    hits,
    question_terms=None,
    explain=True,
    concise=False,
    language=None,
):
    unique_hits = []
    seen_hits = set()
    for hit in hits:
        text, source, page, _ = hit
        key = (source, page, _normalize(text))
        if key not in seen_hits:
            seen_hits.add(key)
            unique_hits.append(hit)
    hits = unique_hits

    french = language == "fr" or (language is None and _is_french(question))
    if not hits:
        if french:
            return (
                "## Aucun passage correspondant trouvé\n\n"
                "Essayez une expression plus précise, un numéro d'article, un nom d'impôt "
                "ou un autre périmètre de documents."
            )
        return "## No matching passages found\n\nTry a more specific phrase, article number, tax name, or document scope."

    if concise:
        return _concise_analysis(hits, french)

    terms = {_normalize(term) for term in (question_terms or []) if term.strip()}
    sources = sorted({source for _, source, _, _ in hits})
    matched_terms = sorted(
        term for term in terms
        if any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", _normalize(text)) for text, _, _, _ in hits)
    )
    report = [
        "## Ce que j'ai trouvé" if french else "## What I found",
        f"J'ai trouvé **{len(hits)} passages** dans "
        f"**{len(sources)} document(s)** pour : « {question.strip()} »"
        if french else
        f"I found **{len(hits)} passages** across **{len(sources)} document(s)** "
        f"that may help with: “{question.strip()}”",
    ]
    if matched_terms:
        report.append(
            (
                "Les extraits mentionnent explicitement : "
                if french else "The excerpts explicitly mention: "
            )
            + ", ".join(f"`{term}`" for term in matched_terms)
            + "."
        )

    if explain:
        explanation = _plain_language_explanation(hits, french)
        report.extend([
            "\n### Explication simple" if french else "\n### Plain-language explanation",
            explanation,
        ])

    report.append(
        "\n### Ce que disent les documents"
        if french else "\n### What the documents say"
    )
    for text, source, page, _ in hits[:8]:
        excerpt = re.sub(r"\s+", " ", DOCUMENT_PREFIX.sub("", text)).strip()
        if len(excerpt) > 700:
            excerpt = excerpt[:697].rsplit(" ", 1)[0] + "..."
        report.append(f"> {excerpt}\n>\n> {_citation(source, page)}")

    sections = [
        (
            "Taux, montants et périodes" if french else "Rates, amounts, and periods",
            VALUE_PATTERN,
        ),
        ("Dates et années" if french else "Dates and years", DATE_PATTERN),
        (
            "Articles et références juridiques" if french else "Articles and legal references",
            ARTICLE_PATTERN,
        ),
        (
            "Conditions et exceptions" if french else "Conditions and exceptions",
            CONDITION_PATTERN,
        ),
    ]
    details = []
    for title, pattern in sections:
        facts = _unique_facts(hits, pattern)
        if facts:
            details.append(f"### {title}\n" + "\n".join(facts))
    if details:
        report.extend([
            "\n### Détails mentionnés dans les passages"
            if french else "\n### Details mentioned in the passages",
            *details,
        ])
    else:
        report.extend([
            "\n### Détails mentionnés dans les passages"
            if french else "\n### Details mentioned in the passages",
            (
                "Aucun taux, montant, date, article, condition ou marqueur d'exception explicite "
                "n'a été repéré dans ces passages."
                if french else
                "No explicit rate, amount, date, article, condition, or exception markers were "
                "detected in these passages."
            ),
        ])

    report.append(
        (
            "\n### Limites\nCe mode intégré recherche et organise le texte des documents ; "
            "il ne déduit pas de conclusion juridique et ne vérifie pas si une règle est "
            "à jour. Vérifiez la disposition complète aux pages citées."
            if french else
            "\n### Limits\nThis built-in mode searches and organizes document text; it does not "
            "infer legal conclusions or verify whether a rule is current. Confirm the full "
            "provision in the cited pages."
        )
    )
    report.append(
        ("\n**Sources citées :** " if french else "\n**Sources found:** ") + " · ".join(
            _citation(source, page)
            for source, page in sorted({(source, page) for _, source, page, _ in hits})
        )
    )
    return "\n\n".join(report)


def analyze_situation(situation, hits, language=None):
    french = language == "fr" or (language is None and _is_french(situation))
    if not hits:
        if french:
            return (
                "## Analyse de votre situation\n\n"
                "Je n'ai pas trouvé de passage correspondant dans les PDF sélectionnés. "
                "Essayez de préciser l'impôt, l'année ou le terme juridique."
            )
        return (
            "## Your situation\n\n"
            "I couldn't find a matching passage in the selected PDFs. Try adding the tax "
            "type, year, or a specific term from the documents."
        )

    facts = []
    for pattern in (VALUE_PATTERN, DATE_PATTERN):
        for match in pattern.finditer(situation):
            value = match.group().strip()
            if value not in facts:
                facts.append(value)
    facts = facts[:5]

    rule_pattern = re.compile(
        rf"(?:{VALUE_PATTERN.pattern})|(?:{DATE_PATTERN.pattern})|"
        rf"(?:{ARTICLE_PATTERN.pattern})|(?:{CONDITION_PATTERN.pattern})",
        re.IGNORECASE,
    )
    relevant_rules = _unique_facts(hits, rule_pattern, limit=4)
    if not relevant_rules:
        relevant_rules = [
            f"- {_excerpt(text, 400)} {_citation(source, page)}"
            for text, source, page, _ in hits[:3]
        ]

    title = "## Analyse de votre situation" if french else "## Your situation"
    intro = (
        "J'ai trouvé des passages qui peuvent être pertinents. Ils ne suffisent pas, à eux "
        "seuls, à confirmer que la règle s'applique à votre cas."
        if french else
        "I found passages that may be relevant. They are not enough on their own to confirm "
        "that a rule applies to your case."
    )
    fact_line = (
        "**Éléments que vous avez indiqués :** " + ", ".join(facts)
        if french and facts else
        "**Details you gave:** " + ", ".join(facts)
        if facts else
        (
            "Je n'ai pas repéré de montant ou de date précise dans votre description."
            if french else "I couldn't identify a specific amount or date in your description."
        )
    )
    rule_heading = (
        "### Règles et conditions à vérifier"
        if french else "### Rules and conditions to check"
    )
    follow_up = (
        "Pour aller plus loin, précisez le type d'impôt, l'année concernée, la base ou le "
        "montant, et si les conditions citées correspondent à votre situation."
        if french else
        "To narrow this down, share the tax type, relevant year, amount or tax base, and "
        "whether the cited conditions match your situation."
    )
    caution = (
        "Vérifiez le texte complet aux pages citées; cette analyse ne constitue pas une "
        "conclusion juridique."
        if french else
        "Check the full text on the cited pages; this is not a legal determination."
    )
    return "\n\n".join([
        title,
        intro,
        fact_line,
        rule_heading,
        "\n".join(relevant_rules),
        follow_up,
        caution,
    ])


def _concise_analysis(hits, french):
    sources = sorted({source for _, source, _, _ in hits})
    intro = (
        f"J'ai trouvé **{len(hits)} passages** dans {', '.join(sources)} qui peuvent "
        "répondre à votre question."
        if french else
        f"I found **{len(hits)} relevant passages** in {', '.join(sources)}."
    )
    points = []
    for text, source, page, _ in hits[:3]:
        excerpt = _excerpt(text, 350)
        points.append(f"- {excerpt} {_citation(source, page)}")

    conditions = _unique_facts(hits, CONDITION_PATTERN, limit=2)
    sections = [
        "## En bref" if french else "## Key points",
        intro,
        "\n".join(points),
    ]
    if conditions:
        sections.extend([
            "### Conditions importantes" if french else "### Important conditions",
            "\n".join(conditions),
        ])
    sections.append(
        "Vérifiez les pages citées avant d'agir; l'extrait seul ne confirme pas son "
        "application à votre cas."
        if french else
        "Check the cited pages before acting; an excerpt alone cannot confirm how the rule "
        "applies to your case."
    )
    return "\n\n".join(sections)


def _excerpt(text, limit):
    excerpt = re.sub(r"\s+", " ", DOCUMENT_PREFIX.sub("", text)).strip()
    if len(excerpt) > limit:
        excerpt = excerpt[:limit - 3].rsplit(" ", 1)[0] + "..."
    return excerpt


def _plain_language_explanation(hits, french):
    paragraphs = []
    direct_facts = []
    direct_pattern = re.compile(
        rf"(?:{VALUE_PATTERN.pattern})|(?:{DATE_PATTERN.pattern})|"
        rf"(?:{ARTICLE_PATTERN.pattern})|(?:{CONDITION_PATTERN.pattern})",
        re.IGNORECASE,
    )
    for text, source, page, _ in hits:
        for sentence in _sentences(text):
            if not direct_pattern.search(sentence):
                continue
            fact = f"- {sentence} {_citation(source, page)}"
            normalized = _normalize(fact)
            if normalized not in {_normalize(existing) for existing in direct_facts}:
                direct_facts.append(fact)
            if len(direct_facts) >= 5:
                break
        if len(direct_facts) >= 5:
            break

    if direct_facts:
        paragraphs.append(
            (
                "Les éléments suivants répondent directement aux informations trouvées "
                "dans les passages les plus proches :\n\n"
                if french else
                "The following points directly answer the information found in the "
                "closest passages:\n\n"
            ) + "\n".join(direct_facts)
        )

    all_text = " ".join(text for text, _, _, _ in hits)
    if VALUE_PATTERN.search(all_text):
        paragraphs.append(
            (
                "Les passages contiennent un taux, montant ou délai. Il ne faut pas "
                "l'appliquer seul : vérifiez les conditions et exceptions citées."
                if french else
                "The passages contain a rate, amount, or time period. Do not apply it "
                "in isolation; check the cited conditions and exceptions."
            )
        )
    if CONDITION_PATTERN.search(all_text):
        paragraphs.append(
            (
                "Le texte comporte des conditions ou réserves : elles limitent la portée "
                "de la règle et doivent être lues avec elle."
                if french else
                "The text contains conditions or qualifications. They limit how the rule "
                "applies and should be read together with it."
            )
        )
    if not paragraphs:
        paragraphs.append(
            (
                "Les extraits ci-dessous montrent le texte correspondant à votre question. "
                "Je ne peux pas en déduire une règle plus large que ce qui est écrit."
                if french else
                "The excerpts below show the text matching your question. I cannot infer "
                "a broader rule than what is written there."
            )
        )
    return "\n\n".join(paragraphs)


def _is_french(text):
    terms = set(re.findall(r"[^\W_]+", _normalize(text)))
    return bool(terms & FRENCH_MARKERS)
