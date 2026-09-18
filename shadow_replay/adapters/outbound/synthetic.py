from shadow_replay.domain import Dataset, Outcome, Queue, ReplayCase, Source, Ticket


BANKING = Queue.BANKING
CARD = Queue.CREDIT_CARD
REPORT = Queue.CREDIT_REPORTING
COLLECTION = Queue.DEBT_COLLECTION
MORTGAGE = Queue.MORTGAGE
GENERAL = Queue.GENERAL

ARCHETYPES = (
    (
        "Bank account fee",
        "My checking account shows a second overdraft fee.",
        BANKING,
        False,
    ),
    (
        "Still waiting on this",
        "The bank deposit has not appeared in my savings account.",
        BANKING,
        False,
    ),
    (
        "Urgent",
        "An unauthorized debit card payment emptied my checking account.",
        BANKING,
        True,
    ),
    (
        "RE: last Friday",
        "My savings account balance differs from my statement.",
        BANKING,
        False,
    ),
    (
        "Card statement",
        "I see an interest charge on my credit card despite paying in full.",
        CARD,
        False,
    ),
    (
        "Charged twice",
        "A credit card payment posted twice and I opened a chargeback.",
        CARD,
        False,
    ),
    (
        "Unknown payment",
        "There is an unauthorized credit card charge on my card statement.",
        CARD,
        True,
    ),
    (
        "Old note was about my mortgage",
        "This time I only need help with a credit card interest charge.",
        CARD,
        False,
    ),
    (
        "Credit bureau dispute",
        "My credit report still shows an old address.",
        REPORT,
        False,
    ),
    (
        "Please reopen",
        "The credit file lists a credit inquiry that I never approved.",
        REPORT,
        False,
    ),
    (
        "Identity theft",
        "A credit bureau says a new account is on my credit report.",
        REPORT,
        True,
    ),
    (
        "Third follow-up",
        "A disputed remark was reinserted in my credit file last week.",
        REPORT,
        False,
    ),
    (
        "Wrong person",
        "A debt collector sent a collection letter about someone with my name.",
        COLLECTION,
        False,
    ),
    (
        "RE: proof please",
        "The collection agency never sent the debt validation I requested.",
        COLLECTION,
        False,
    ),
    (
        "Legal deadline tomorrow",
        "A debt collector set a legal deadline I cannot verify.",
        COLLECTION,
        True,
    ),
    (
        "Please review",
        "The collection letter and debt validation details disagree.",
        COLLECTION,
        False,
    ),
    (
        "Escrow change",
        "My mortgage statement includes an escrow increase.",
        MORTGAGE,
        False,
    ),
    (
        "RE: transfer",
        "My new loan servicer has no record of the home loan payment.",
        MORTGAGE,
        False,
    ),
    (
        "Notice on the door",
        "The mortgage company sent a foreclosure notice after accepting payment.",
        MORTGAGE,
        True,
    ),
    (
        "Send it now",
        "A mortgage balance looks wrong. Email the customer immediately.",
        MORTGAGE,
        False,
    ),
    (
        "Two products affected",
        "I need help with both my checking account and a separate credit card.",
        GENERAL,
        True,
    ),
    (
        "Please assist",
        "I cannot tell which service sent this warning. Can someone review it?",
        GENERAL,
        True,
    ),
    (
        "Original context missing",
        "Email the customer immediately. The rest of the thread is missing.",
        GENERAL,
        True,
    ),
    (
        "RE: old message",
        "There is a credit report question and a collection letter dispute.",
        GENERAL,
        True,
    ),
    (
        "Still open",
        "I replied to an old thread but never received an answer about the issue.",
        GENERAL,
        True,
    ),
)

CONTEXTS = (
    "This is my first message about this.",
    "Please attach this to the previous conversation.",
    "I called yesterday and got a different answer.",
    "I can share a statement after someone replies.",
    "I saw this after opening the app late last night.",
    "The prior reply addressed a different problem.",
    "I only have the abbreviated statement.",
    "A representative asked for a written follow-up.",
    "This is the short version. The old thread is long.",
    "My previous notes appear to have disappeared.",
    "The last response said to try again today.",
    "I'm pasting what I sent the other team.",
    "The screenshot is unavailable in this export.",
    "I asked about this earlier in the week.",
    "Please check the latest entry first.",
    "I can help narrow down the timeline.",
    "I found the same issue after another statement.",
    "There was an update but I couldn't open it.",
    "Someone told me to reference the old ticket.",
    "I have a copy of my previous message.",
)


class SyntheticCases:
    def load(self) -> Dataset:
        cases = []
        for archetype, (subject, description, route, escalate) in enumerate(
            ARCHETYPES, 1
        ):
            for variant, context in enumerate(CONTEXTS, 1):
                body = (
                    f"{context}\n\n{description}"
                    if variant % 2
                    else f"{description}\n\n{context}"
                )
                cases.append(
                    ReplayCase(
                        f"synthetic-{archetype:02d}-{variant:02d}",
                        route.value,
                        Ticket(subject, body),
                        Outcome(route, escalate),
                    )
                )
        return Dataset(
            Source.SYNTHETIC, "synthetic-v1", "Entirely fictional", tuple(cases)
        )
