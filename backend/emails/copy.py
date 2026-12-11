"""Localized copy for lifecycle emails, keyed by step then locale.

This is app-string copy (like the reader's paraglide catalog), not library
content, so it is translated per locale. English, Spanish and Portuguese live
inline below; every other language is one JSON file per language in
``copy_data/<lang>.json`` (``{step: block}``), merged in at import. A locale with
no block for a step falls back to English. ``tests_copy`` holds every
translation to the English shape: the same keys and paragraph count, the same
``{placeholders}``, the same ``cta_path``. To add a step, add an entry to
``LIFECYCLE`` (English at least) and register it in :mod:`emails.lifecycle`.

Each block is a flat dict of strings; ``{name}`` is filled at render time.
``cta_path`` is a path on the reader site the button points to ("" = home).

A block may instead be written as blocks — ``{"subject", "preheader",
"blocks": [...]}`` in the designer's own format (emails/blocks.py) — for an
email that needs more than paragraphs (a second heading, a divider). The
designer then opens on exactly that layout. A language can keep the flat shape
while the English is in blocks: it sends its own words until it is rolled out.
"""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_LOCALE = "en"


def base_lang(locale: str) -> str:
    """A profile locale reduced to its base language code (``pt-BR`` → ``pt``).

    The one place email localization normalizes a locale, shared by the copy
    lookup and the renderer so the two can't disagree.
    """
    return (locale or DEFAULT_LOCALE).split("-")[0].lower()


#: What ``{name}`` becomes for a reader with no name on their account — in the
#: email's language, or "Hola friend:" goes out. Unlisted languages use English.
FRIEND: dict[str, str] = {
    "en": "friend",
    "es": "amigo",
    "pt": "amigo",
    "fr": "ami",
    "sw": "rafiki",
    "lg": "mukwano",
    "ar": "صديقي",
    "hi": "मित्र",
    "uk": "друже",
    "am": "ወዳጄ",
    "vi": "bạn",
    # Not "friend": the copy greets "{name}님", so an unnamed reader is 독자님.
    "ko": "독자",
    # The copy greets "{name}様", so an unnamed reader is 読者様.
    "ja": "読者",
    # "Здравствуйте, {name}!" — an unnamed reader is addressed as a reader.
    "ru": "дорогой читатель",
    # "{name}，你好" — an unnamed reader is addressed as 读者.
    "zh": "读者",
}


LIFECYCLE: dict[str, dict[str, dict[str, object]]] = {
    "welcome": {
        "en": {
            "subject": "Welcome to Ochorus",
            "preheader": "A free library of Christian classics, in your language.",
            "blocks": [
                {"type": "heading", "text": "Welcome to Ochorus"},
                {"type": "text", "text": "Hello {first_name},"},
                {"type": "text", "text": "Thank you for joining Ochorus. We're so glad you're here."},
                {
                    "type": "text",
                    "text": "Ochorus is a free online library of classic Christian books, "
                    "sermons and biographies, in many languages. We are a ministry "
                    "founded in 2021, based in Victoria, Canada and Kampala, Uganda, "
                    "with one mission: *to put the great Christian classics in the "
                    "hands of readers everywhere, at no cost.*",
                },
                {
                    "type": "text",
                    "text": "We find great Christian books in the public domain, edit them "
                    "carefully for easy reading, and publish them here: **free to read, "
                    "free to keep, with no ads and nothing to unlock.**",
                },
                {"type": "divider"},
                {"type": "heading", "text": "What you'll find"},
                {
                    "type": "text",
                    "text": "BOOKS: the great works of prayer, devotion and the deeper "
                    "life, from Andrew Murray to Thomas à Kempis.\n\n"
                    "SERMONS: timeless preaching from Charles Spurgeon and others.\n\n"
                    "READING PLANS: a few minutes a day, one chapter at a time.\n\n"
                    "BIOGRAPHIES: the lives of the men and women behind the books.",
                },
                {"type": "divider"},
                {
                    "type": "text",
                    "text": "The best way to begin is simply to start reading. Pick a book "
                    "that draws you, or let a short reading plan carry you a few "
                    "minutes a day.",
                },
                {"type": "button", "label": "Start reading", "path": "welcome"},
                {"type": "text", "text": "Grace and peace,\nThe Ochorus team"},
            ],
        },
        "es": {
            "subject": "Bienvenido a Ochorus",
            "preheader": "Una biblioteca serena de clásicos cristianos, gratis para siempre.",
            "heading": "Bienvenido a Ochorus",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Gracias por unirte a Ochorus, una biblioteca gratuita y sin "
                "publicidad de clásicos cristianos de dominio público, en tu idioma.",
                "Todo lo que hay aquí es tuyo para leer: las grandes obras sobre "
                "la oración, la devoción y la vida profunda. Nada que comprar, "
                "nada que desbloquear.",
                "La mejor manera de empezar es simplemente leer. Elige un libro "
                "que te atraiga, o deja que un breve plan de lectura te acompañe "
                "unos minutos al día.",
            ],
            "cta_label": "Empezar a leer",
            "cta_path": "welcome",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "Bem-vindo ao Ochorus",
            "preheader": "Uma biblioteca tranquila de clássicos cristãos, grátis para sempre.",
            "heading": "Bem-vindo ao Ochorus",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Obrigado por se juntar ao Ochorus — uma biblioteca gratuita e "
                "sem anúncios de clássicos cristãos de domínio público, no seu idioma.",
                "Tudo aqui é seu para ler: as grandes obras sobre oração, devoção "
                "e a vida mais profunda. Nada a comprar, nada a desbloquear.",
                "A melhor forma de começar é simplesmente ler. Escolha um livro "
                "que o atraia, ou deixe que um breve plano de leitura o acompanhe "
                "alguns minutos por dia.",
            ],
            "cta_label": "Começar a ler",
            "cta_path": "welcome",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    "pick_plan": {
        "en": {
            "subject": "A few minutes a day",
            "preheader": "A short reading plan is the easiest way to begin.",
            "heading": "Find your rhythm",
            "greeting": "Hello {name},",
            "paragraphs": [
                "The readers who stay with Ochorus almost always start the same "
                "way — with a short reading plan that asks only a few minutes a "
                "day.",
                "A plan carries you through a classic a little at a time, so the "
                "reading never piles up and the habit forms on its own. Pick one "
                "that fits the season you're in.",
            ],
            "cta_label": "Browse reading plans",
            "cta_path": "plans",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Unos minutos al día",
            "preheader": "Un breve plan de lectura es la forma más fácil de empezar.",
            "heading": "Encuentra tu ritmo",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Los lectores que se quedan en Ochorus casi siempre empiezan de "
                "la misma manera: con un breve plan de lectura que solo pide unos "
                "minutos al día.",
                "Un plan te lleva a través de un clásico poco a poco, para que la "
                "lectura nunca se acumule y el hábito se forme solo. Elige el que "
                "se ajuste al momento en que estás.",
            ],
            "cta_label": "Ver planes de lectura",
            "cta_path": "plans",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "Alguns minutos por dia",
            "preheader": "Um breve plano de leitura é a forma mais fácil de começar.",
            "heading": "Encontre o seu ritmo",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Os leitores que ficam no Ochorus quase sempre começam da mesma "
                "forma: com um breve plano de leitura que pede apenas alguns "
                "minutos por dia.",
                "Um plano leva-o através de um clássico aos poucos, para que a "
                "leitura nunca se acumule e o hábito se forme por si. Escolha o "
                "que se ajusta ao momento em que está.",
            ],
            "cta_label": "Ver planos de leitura",
            "cta_path": "plans",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    "finish_first_book": {
        "en": {
            "subject": "Pick up where you left off",
            "preheader": "Your first book is waiting — a few minutes a day finishes it.",
            "heading": "Finish what you started",
            "greeting": "Hello {name},",
            "paragraphs": [
                "You’ve started reading — that’s the hardest step, and you’ve "
                "already taken it. The book you opened is saved right where you "
                "left off.",
                "Finishing your first book is its own quiet reward. A few minutes "
                "a day is all it takes; the rest keeps your place for you.",
            ],
            "cta_label": "Continue reading",
            "cta_path": "reading",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Retoma donde lo dejaste",
            "preheader": "Tu primer libro te espera; unos minutos al día bastan para terminarlo.",
            "heading": "Termina lo que empezaste",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Ya empezaste a leer, que es el paso más difícil, y ya lo diste. "
                "El libro que abriste está guardado justo donde lo dejaste.",
                "Terminar tu primer libro es una recompensa en sí misma. Bastan "
                "unos minutos al día; nosotros te guardamos el lugar.",
            ],
            "cta_label": "Seguir leyendo",
            "cta_path": "reading",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "Retome de onde parou",
            "preheader": "O seu primeiro livro espera por si — uns minutos por dia bastam.",
            "heading": "Termine o que começou",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Já começou a ler — esse é o passo mais difícil, e já o deu. O "
                "livro que abriu está guardado exatamente onde parou.",
                "Terminar o seu primeiro livro é uma recompensa em si. Bastam uns "
                "minutos por dia; nós guardamos o seu lugar.",
            ],
            "cta_label": "Continuar a ler",
            "cta_path": "reading",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    "classic": {
        "en": {
            "subject": "A classic worth your time",
            "preheader": "Centuries of readers can't all be wrong.",
            "heading": "Something worth reading",
            "greeting": "Hello {name},",
            "paragraphs": [
                "If you're not sure where to start, start with a book that has "
                "already outlasted every fashion — a classic that generations of "
                "readers have returned to.",
                "These are short, deep, and quietly life-changing: Andrew "
                "Murray on humility, Brother Lawrence on the presence of God, "
                "Thomas à Kempis on the imitation of Christ. Open one tonight.",
            ],
            "cta_label": "Explore the library",
            "cta_path": "books",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Un clásico que vale tu tiempo",
            "preheader": "Siglos de lectores no pueden estar todos equivocados.",
            "heading": "Algo que vale la pena leer",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Si no sabes por dónde empezar, empieza con un libro que ya ha "
                "sobrevivido a todas las modas: un clásico al que generaciones de "
                "lectores han vuelto una y otra vez.",
                "Son breves, profundos y silenciosamente transformadores: Andrew "
                "Murray sobre la humildad, el hermano Lorenzo sobre la presencia "
                "de Dios, Tomás de Kempis sobre la imitación de Cristo. Abre uno "
                "esta noche.",
            ],
            "cta_label": "Explorar la biblioteca",
            "cta_path": "books",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "Um clássico que vale o seu tempo",
            "preheader": "Séculos de leitores não podem estar todos errados.",
            "heading": "Algo que vale a pena ler",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Se não sabe por onde começar, comece com um livro que já "
                "sobreviveu a todas as modas: um clássico ao qual gerações de "
                "leitores voltaram vezes sem conta.",
                "São breves, profundos e silenciosamente transformadores: Andrew "
                "Murray sobre a humildade, o irmão Lourenço sobre a presença de "
                "Deus, Tomás de Kempis sobre a imitação de Cristo. Abra um esta "
                "noite.",
            ],
            "cta_label": "Explorar a biblioteca",
            "cta_path": "books",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    "comeback": {
        "en": {
            "subject": "Your reading is waiting",
            "preheader": "Pick up right where you left off.",
            "heading": "Come back to it",
            "greeting": "Hello {name},",
            "paragraphs": [
                "It's been a little while — and that's alright. The books are "
                "patient, and everything you started is exactly where you left it.",
                "A few quiet minutes is all it takes to pick the thread back up. "
                "Your place is saved and waiting whenever you are.",
            ],
            "cta_label": "Continue reading",
            "cta_path": "",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Tu lectura te espera",
            "preheader": "Continúa justo donde lo dejaste.",
            "heading": "Vuelve a ella",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Ha pasado un tiempo, y no pasa nada. Los libros son pacientes, y "
                "todo lo que empezaste está exactamente donde lo dejaste.",
                "Unos pocos minutos tranquilos es todo lo que hace falta para "
                "retomar el hilo. Tu lugar está guardado y esperándote cuando "
                "quieras.",
            ],
            "cta_label": "Seguir leyendo",
            "cta_path": "",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "A sua leitura está à espera",
            "preheader": "Continue exatamente de onde parou.",
            "heading": "Volte a ela",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Já passou algum tempo — e não faz mal. Os livros são pacientes, "
                "e tudo o que começou está exatamente onde o deixou.",
                "Bastam uns minutos tranquilos para retomar o fio. O seu lugar "
                "está guardado e à sua espera quando quiser.",
            ],
            "cta_label": "Continuar a ler",
            "cta_path": "",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    "winback": {
        "en": {
            "subject": "Your library is still here",
            "preheader": "It’s been a while — your place is kept, and it’s all still free.",
            "heading": "We’ve kept your place",
            "greeting": "Hello {name},",
            "paragraphs": [
                "It’s been a while since you visited Ochorus, and that’s all "
                "right — life is full. We just wanted you to know your library "
                "is still here, exactly as you left it.",
                "Everything is still free, still ad-free, still yours: the great "
                "works of prayer and the deeper life, in your language. Whenever "
                "you have a few quiet minutes, a good book is waiting.",
            ],
            "cta_label": "Come back to Ochorus",
            "cta_path": "",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Tu biblioteca sigue aquí",
            "preheader": "Ha pasado un tiempo; tu lugar está guardado y todo sigue siendo gratis.",
            "heading": "Te guardamos el lugar",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Ha pasado un tiempo desde tu última visita a Ochorus, y no "
                "pasa nada: la vida está llena. Solo queríamos que supieras que "
                "tu biblioteca sigue aquí, tal como la dejaste.",
                "Todo sigue siendo gratuito, sin publicidad y tuyo: las grandes "
                "obras sobre la oración y la vida profunda, en tu idioma. Cuando "
                "tengas unos minutos de calma, un buen libro te espera.",
            ],
            "cta_label": "Vuelve a Ochorus",
            "cta_path": "",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "A sua biblioteca continua aqui",
            "preheader": "Já faz algum tempo — o seu lugar está guardado e continua tudo gratuito.",
            "heading": "Guardámos o seu lugar",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Já faz algum tempo desde a sua última visita ao Ochorus, e não "
                "faz mal — a vida é cheia. Só queríamos que soubesse que a sua "
                "biblioteca continua aqui, tal como a deixou.",
                "Continua tudo gratuito, sem publicidade e seu: as grandes obras "
                "sobre a oração e a vida profunda, no seu idioma. Quando tiver "
                "uns minutos tranquilos, um bom livro está à espera.",
            ],
            "cta_label": "Volte ao Ochorus",
            "cta_path": "",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    # Finish-the-series nudge. Dynamic per reader: ``{finished}`` is the book they
    # just finished and ``{next}`` the next volume — both filled at render time
    # (emails/rendering.py), like ``{name}``. ``cta_path`` is set per reader (it
    # points at the next volume), so the block's value here is only a fallback.
    "finish_series": {
        "en": {
            "subject": "The story continues: {next}",
            "preheader": "You finished {finished} — the next volume is waiting.",
            "heading": "Ready for the next one?",
            "greeting": "Hello {name},",
            "paragraphs": [
                "You finished {finished} — we hope it was time well spent.",
                "It’s part of a series, and the next volume, {next}, is ready "
                "for you whenever you are. One book leads into the next.",
            ],
            "cta_label": "Start {next}",
            "cta_path": "",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "La historia continúa: {next}",
            "preheader": "Terminaste {finished}; el siguiente volumen te espera.",
            "heading": "¿Listo para el siguiente?",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Terminaste {finished}, y esperamos que haya sido un tiempo bien "
                "aprovechado.",
                "Forma parte de una serie, y el siguiente volumen, {next}, está "
                "listo para cuando quieras. Un libro lleva al siguiente.",
            ],
            "cta_label": "Empezar {next}",
            "cta_path": "",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "A história continua: {next}",
            "preheader": "Terminou {finished} — o próximo volume está à espera.",
            "heading": "Pronto para o próximo?",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Terminou {finished}, e esperamos que tenha sido tempo bem "
                "passado.",
                "Faz parte de uma série, e o próximo volume, {next}, está pronto "
                "para quando quiser. Um livro leva ao seguinte.",
            ],
            "cta_label": "Começar {next}",
            "cta_path": "",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    # Reading-plan reminder: today's reading from a plan the reader started,
    # at the time they chose. ``{plan}``, ``{day}``, ``{total}`` and
    # ``{reading}`` (the chapter or article title) are filled at render time.
    "plan_reminder": {
        "en": {
            "subject": "Day {day} · {plan}",
            "preheader": "Today’s reading: {reading}",
            "heading": "{reading}",
            "greeting": "Hello {name},",
            "paragraphs": [
                "Day {day} of {total} in {plan} is ready for you.",
            ],
            "cta_label": "Read day {day}",
            "cta_path": "",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Día {day} · {plan}",
            "preheader": "La lectura de hoy: {reading}",
            "heading": "{reading}",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "El día {day} de {total} de {plan} está listo para ti.",
            ],
            "cta_label": "Leer el día {day}",
            "cta_path": "",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "Dia {day} · {plan}",
            "preheader": "A leitura de hoje: {reading}",
            "heading": "{reading}",
            "greeting": "Olá {name},",
            "paragraphs": [
                "O dia {day} de {total} de {plan} está pronto para você.",
            ],
            "cta_label": "Ler o dia {day}",
            "cta_path": "",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    # Sent once instead of reminders after a few days without reading; the
    # reminders then pause until the reader reads again.
    "plan_paused": {
        "en": {
            "subject": "Your place in {plan} is saved",
            "preheader": "Pick it up whenever you’re ready.",
            "heading": "Your place is saved",
            "greeting": "Hello {name},",
            "paragraphs": [
                "You stopped at day {day} of {plan}. No pressure — it’s there "
                "whenever you’re ready.",
                "We’ve paused your daily reminders. Read the next day and they’ll "
                "start again.",
            ],
            "cta_label": "Read day {day}",
            "cta_path": "",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Tu lugar en {plan} está guardado",
            "preheader": "Retómalo cuando quieras.",
            "heading": "Tu lugar está guardado",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Te quedaste en el día {day} de {plan}. Sin prisa: sigue ahí "
                "para cuando quieras.",
                "Hemos pausado tus recordatorios diarios. Lee el día siguiente y "
                "volverán a empezar.",
            ],
            "cta_label": "Leer el día {day}",
            "cta_path": "",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "O seu lugar em {plan} está guardado",
            "preheader": "Retome quando quiser.",
            "heading": "O seu lugar está guardado",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Você parou no dia {day} de {plan}. Sem pressa: continua lá "
                "para quando quiser.",
                "Pausamos os seus lembretes diários. Leia o dia seguinte e eles "
                "voltam a começar.",
            ],
            "cta_label": "Ler o dia {day}",
            "cta_path": "",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    # Reading milestone. ``{count}`` is the milestone reached (filled at render
    # time, like ``{name}``). A celebration, so a warm subject and a gentle CTA
    # back to the library for the next one.
    "milestone": {
        "en": {
            "subject": "{count} books — well done",
            "preheader": "A real milestone. Here’s to the next one.",
            "heading": "{count} books read",
            "greeting": "Hello {name},",
            "paragraphs": [
                "You’ve now finished {count} books on Ochorus — that’s a genuine "
                "milestone, and worth pausing to mark.",
                "Each one is a classic that has steadied and stirred readers for "
                "generations, and you’ve read it through. Here’s to the next, "
                "whenever you’re ready.",
            ],
            "cta_label": "Find your next book",
            "cta_path": "",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "{count} libros: bien hecho",
            "preheader": "Todo un logro. Por el siguiente.",
            "heading": "{count} libros leídos",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Ya has terminado {count} libros en Ochorus, y eso es todo un "
                "logro que vale la pena celebrar.",
                "Cada uno es un clásico que ha fortalecido y conmovido a lectores "
                "durante generaciones, y lo has leído entero. Por el siguiente, "
                "cuando quieras.",
            ],
            "cta_label": "Encuentra tu próximo libro",
            "cta_path": "",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "{count} livros: parabéns",
            "preheader": "Um verdadeiro marco. Ao próximo.",
            "heading": "{count} livros lidos",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Já terminou {count} livros no Ochorus — isso é um verdadeiro "
                "marco, e vale a pena parar para celebrar.",
                "Cada um é um clássico que fortaleceu e tocou leitores durante "
                "gerações, e leu-o até ao fim. Ao próximo, quando quiser.",
            ],
            "cta_label": "Encontre o seu próximo livro",
            "cta_path": "",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    # The monthly digest and "new in your language" (emails/auto_emails.py). Not
    # drip steps: these blocks are the fixed words around an email the system
    # builds from the library. ``{chapter}`` is the chapter a reader reached and
    # ``{language}`` the language's own name, both filled at build/render time.
    "digest": {
        "en": {
            "subject": "Your month on Ochorus",
            "preheader": "What’s new in the library, and a few things to read next.",
            "heading": "Your month on Ochorus",
            "greeting": "Hello {name},",
            "paragraphs": [
                "Here is what’s new in the library this month, with a few things worth reading next."
            ],
            "cta_label": "Explore the library",
            "cta_path": "books",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
            "continue_heading": "Continue reading",
            "continue_label": "Pick up at chapter {chapter}",
            "new_heading": "New this month",
            "quote_heading": "A line worth keeping",
            "plan_heading": "A plan to start",
        },
        "es": {
            "subject": "Tu mes en Ochorus",
            "preheader": "Lo nuevo en la biblioteca y algunas lecturas para seguir.",
            "heading": "Tu mes en Ochorus",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Esto es lo nuevo en la biblioteca este mes, con algunas lecturas que vale la pena empezar."
            ],
            "cta_label": "Explora la biblioteca",
            "cta_path": "books",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
            "continue_heading": "Sigue leyendo",
            "continue_label": "Retoma en el capítulo {chapter}",
            "new_heading": "Nuevo este mes",
            "quote_heading": "Una frase para guardar",
            "plan_heading": "Un plan para empezar",
        },
        "pt": {
            "subject": "O seu mês no Ochorus",
            "preheader": "As novidades da biblioteca e algumas leituras para continuar.",
            "heading": "O seu mês no Ochorus",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Eis as novidades da biblioteca este mês, com algumas leituras que vale a pena começar."
            ],
            "cta_label": "Explore a biblioteca",
            "cta_path": "books",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
            "continue_heading": "Continue a ler",
            "continue_label": "Retome no capítulo {chapter}",
            "new_heading": "Novo este mês",
            "quote_heading": "Uma frase para guardar",
            "plan_heading": "Um plano para começar",
        },
    },
    "new_in_language": {
        "en": {
            "subject": "New in {language} on Ochorus",
            "preheader": "Just published in your language.",
            "heading": "New in {language}",
            "greeting": "Hello {name},",
            "paragraphs": [
                "These classics were just published in {language} on Ochorus. Every one is free to read, today."
            ],
            "cta_label": "See everything in the library",
            "cta_path": "books",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
        },
        "es": {
            "subject": "Nuevo en {language} en Ochorus",
            "preheader": "Recién publicado en tu idioma.",
            "heading": "Nuevo en {language}",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "Estos clásicos acaban de publicarse en {language} en Ochorus. Todos se pueden leer gratis, hoy mismo."
            ],
            "cta_label": "Ver toda la biblioteca",
            "cta_path": "books",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
        },
        "pt": {
            "subject": "Novo em {language} no Ochorus",
            "preheader": "Acabado de publicar na sua língua.",
            "heading": "Novo em {language}",
            "greeting": "Olá {name},",
            "paragraphs": [
                "Estes clássicos acabam de ser publicados em {language} no Ochorus. Todos podem ser lidos gratuitamente, hoje mesmo."
            ],
            "cta_label": "Ver toda a biblioteca",
            "cta_path": "books",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
        },
    },
    # The weekly recap (emails/weekly_recap.py): Sunday evening, the reader's
    # week. Not a fixed email: the code builds it per reader from these words.
    # The figures have a label each, one/other ("1 day read", "4 days read");
    # a language with more plural forms words its labels so the number never
    # changes the noun.
    "weekly_recap": {
        "en": {
            "subject": "Your week on Ochorus",
            "preheader": "Look at all the reading you did this week!",
            "heading": "Your week on Ochorus",
            "greeting": "Hello {name},",
            "paragraphs": [
                "Looking for something new?",
            ],
            "cta_label": "Explore the library",
            "cta_path": "books",
            "signoff": "Grace and peace,",
            "signature": "The Ochorus team",
            "quiet_subject": "A fresh week is coming",
            "quiet_preheader": "Good books are waiting for you, whenever you’re ready.",
            "quiet_heading": "A fresh week starts tomorrow",
            "quiet_text": "Life gets full, and that’s okay. A fresh week starts tomorrow, and your book is right where you left it.",
            "quiet_text_none": "Life gets full, and that’s okay. A fresh week starts tomorrow, with good books waiting whenever you’re ready.",
            "weekdays": "M|T|W|T|F|S|S",
            "active_text": "What a week! Here’s how your reading went.",
            "stat_days_one": "day read",
            "stat_days_other": "days read",
            "stat_minutes_one": "minute",
            "stat_minutes_other": "minutes",
            "stat_streak": "day streak",
            "stat_works_one": "book or sermon",
            "stat_works_other": "books & sermons",
            "goal_line": "You read on {count} of your {goal} planned days.",
            "goal_met_one": "You reached your weekly goal! 🎉",
            "goal_met_other": "You reached your goal of {goal} days! 🎉",
            "lamps_caption": "Every lit lamp is a day you read.",
            "read_heading": "Pick up where you left off",
            "chapter_line": "Chapter {chapter} of {chapters}",
            "chapter_pct_line": "Chapter {chapter} of {chapters} · {pct}%",
            "next_chapter": "Next: {title}",
            "continue_label": "Continue reading",
            "start_label": "Start reading",
            "finished_eyebrow": "Finished",
            "finished_cheer": "Well done, {name}! 🎉",
            "milestone_line": "That’s {count} books finished on Ochorus! 📚",
            "also_heading": "Also this week",
            "open_label": "Open",
            "sermon_label": "Sermon",
            "next_heading": "Ready for your next one?",
            "series_label": "Read the next volume",
            "plan_label": "Continue the plan",
            "quiet_pct_line": "You’re already {pct}% of the way through!",
            "try_heading": "Here’s one to try",
            "new_heading": "New in {language} this week",
        },
        "es": {
            "subject": "Tu semana en Ochorus",
            "preheader": "¡Mira todo lo que leíste esta semana!",
            "heading": "Tu semana en Ochorus",
            "greeting": "Hola {name}:",
            "paragraphs": [
                "¿Buscas algo nuevo?",
            ],
            "cta_label": "Explora la biblioteca",
            "cta_path": "books",
            "signoff": "Gracia y paz,",
            "signature": "El equipo de Ochorus",
            "quiet_subject": "Se acerca una semana nueva",
            "quiet_preheader": "Buenos libros te esperan, cuando quieras.",
            "quiet_heading": "Mañana empieza una semana nueva",
            "quiet_text": "La vida se llena, y está bien. Mañana empieza una semana nueva, y tu libro está justo donde lo dejaste.",
            "quiet_text_none": "La vida se llena, y está bien. Mañana empieza una semana nueva, con buenos libros esperándote cuando quieras.",
            "weekdays": "L|M|X|J|V|S|D",
            "active_text": "¡Qué semana! Así fue tu lectura.",
            "stat_days_one": "día de lectura",
            "stat_days_other": "días de lectura",
            "stat_minutes_one": "minuto",
            "stat_minutes_other": "minutos",
            "stat_streak": "días seguidos",
            "stat_works_one": "libro o sermón",
            "stat_works_other": "libros y sermones",
            "goal_line": "Leíste {count} de los {goal} días que planeaste.",
            "goal_met_one": "¡Alcanzaste tu meta semanal! 🎉",
            "goal_met_other": "¡Alcanzaste tu meta de {goal} días! 🎉",
            "lamps_caption": "Cada lámpara encendida es un día de lectura.",
            "read_heading": "Retoma donde lo dejaste",
            "chapter_line": "Capítulo {chapter} de {chapters}",
            "chapter_pct_line": "Capítulo {chapter} de {chapters} · {pct} %",
            "next_chapter": "A continuación: {title}",
            "continue_label": "Seguir leyendo",
            "start_label": "Empezar a leer",
            "finished_eyebrow": "Terminado",
            "finished_cheer": "¡Bien hecho, {name}! 🎉",
            "milestone_line": "¡Ya son {count} libros terminados en Ochorus! 📚",
            "also_heading": "También esta semana",
            "open_label": "Abrir",
            "sermon_label": "Sermón",
            "next_heading": "¿Te animas con el siguiente?",
            "series_label": "Lee el siguiente volumen",
            "plan_label": "Continúa el plan",
            "quiet_pct_line": "¡Ya llevas el {pct} % del libro!",
            "try_heading": "Uno para probar",
            "new_heading": "Nuevo en {language} esta semana",
        },
        "pt": {
            "subject": "A sua semana no Ochorus",
            "preheader": "Veja tudo o que leu esta semana!",
            "heading": "A sua semana no Ochorus",
            "greeting": "Olá {name},",
            "paragraphs": [
                "À procura de algo novo?",
            ],
            "cta_label": "Explore a biblioteca",
            "cta_path": "books",
            "signoff": "Graça e paz,",
            "signature": "A equipa do Ochorus",
            "quiet_subject": "Aí vem uma semana nova",
            "quiet_preheader": "Bons livros à sua espera, quando quiser.",
            "quiet_heading": "Amanhã começa uma semana nova",
            "quiet_text": "A vida fica cheia, e não faz mal. Amanhã começa uma semana nova, e o seu livro está onde o deixou.",
            "quiet_text_none": "A vida fica cheia, e não faz mal. Amanhã começa uma semana nova, com bons livros à sua espera quando quiser.",
            "weekdays": "S|T|Q|Q|S|S|D",
            "active_text": "Que semana! Veja como correu a sua leitura.",
            "stat_days_one": "dia de leitura",
            "stat_days_other": "dias de leitura",
            "stat_minutes_one": "minuto",
            "stat_minutes_other": "minutos",
            "stat_streak": "dias seguidos",
            "stat_works_one": "livro ou sermão",
            "stat_works_other": "livros e sermões",
            "goal_line": "Leu em {count} dos {goal} dias que planeou.",
            "goal_met_one": "Atingiu a sua meta semanal! 🎉",
            "goal_met_other": "Atingiu a sua meta de {goal} dias! 🎉",
            "lamps_caption": "Cada lâmpada acesa é um dia de leitura.",
            "read_heading": "Continue onde parou",
            "chapter_line": "Capítulo {chapter} de {chapters}",
            "chapter_pct_line": "Capítulo {chapter} de {chapters} · {pct}%",
            "next_chapter": "A seguir: {title}",
            "continue_label": "Continuar a ler",
            "start_label": "Começar a ler",
            "finished_eyebrow": "Terminado",
            "finished_cheer": "Muito bem, {name}! 🎉",
            "milestone_line": "Já são {count} livros terminados no Ochorus! 📚",
            "also_heading": "Também esta semana",
            "open_label": "Abrir",
            "sermon_label": "Sermão",
            "next_heading": "Pronto para o próximo?",
            "series_label": "Leia o volume seguinte",
            "plan_label": "Continue o plano",
            "quiet_pct_line": "Já vai em {pct}% do livro!",
            "try_heading": "Um para experimentar",
            "new_heading": "Novo em {language} esta semana",
        },
    },
}


#: Per-language JSON copy (see the module docstring).
COPY_DATA = Path(__file__).with_name("copy_data")


def _load_copy_data() -> None:
    for path in sorted(COPY_DATA.glob("*.json")):
        lang = path.stem
        for step, block in json.loads(path.read_text(encoding="utf-8")).items():
            if step in LIFECYCLE:
                LIFECYCLE[step][lang] = block


_load_copy_data()


def step_copy(step: str, locale: str) -> dict[str, object]:
    """The copy for ``step`` in ``locale``, falling back to English."""
    by_locale = LIFECYCLE[step]
    return by_locale.get(base_lang(locale), by_locale[DEFAULT_LOCALE])


def welcome_copy(locale: str) -> dict[str, object]:
    """Back-compat accessor for the welcome step."""
    return step_copy("welcome", locale)
