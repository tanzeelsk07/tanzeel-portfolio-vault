"""Multilingual stopwords, exception/absolute cue sets, and cross-script concept canonicalization."""

from __future__ import annotations

STOPWORDS_EN = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "are", "was", "were", "has", "have", "had",
    "will", "can", "may", "your", "our", "you", "not", "but", "into", "after", "before", "when", "then",
    "also", "they", "them", "been", "being", "than", "more", "very", "such", "about", "there", "their",
    "its", "per", "under", "shall", "should", "would", "could", "all", "any", "each", "only",
})

STOPWORDS_HI = frozenset({
    "के", "का", "की", "को", "में", "से", "पर", "है", "हैं", "था", "थे", "थी", "और", "या", "यह", "वह",
    "कि", "भी", "तो", "ही", "जो", "एक", "इस", "उस", "लिए", "द्वारा", "होता", "होती", "जाता", "जाएगा",
    "आप", "आपका", "आपकी", "कृपया", "तथा", "एवं",
})

STOPWORDS_MR = frozenset({
    "आणि", "किंवा", "आहे", "आहेत", "होते", "होती", "त्या", "या", "हे", "ती", "ते", "च्या", "मध्ये",
    "साठी", "पासून", "पर्यंत", "तुम्ही", "तुमचे", "करून", "असून", "वरील", "असे", "असा", "झाले",
})

STOPWORDS_HINGLISH = frozenset({
    "ke", "ki", "ka", "ko", "mein", "me", "se", "hai", "hain", "aur", "ya", "ye", "wo", "bhi", "to",
    "hi", "jo", "ek", "is", "us", "liye", "aap", "aapka", "aapki", "aapko", "hoga", "jayega", "kar",
})

STOPWORDS_ALL: frozenset[str] = STOPWORDS_EN | STOPWORDS_HI | STOPWORDS_MR | STOPWORDS_HINGLISH

EXCEPTION_TERMS: tuple[str, ...] = (
    # English
    "except", "unless", "however", "pending", "no fixed", "not guaranteed", "holiday",
    "dispute", "subject to", "caveat", "bank reconciliation", "may take longer", "excluding",
    # Hindi
    "अपवाद", "बशर्ते", "हालांकि", "लंबित", "कोई निश्चित", "गारंटी नहीं", "अवकाश", "विवाद",
    "के अधीन", "बैंक मिलान", "अतिरिक्त समय",
    # Marathi
    "वगळता", "परंतु", "प्रलंबित", "निश्चित नाही", "हमी नाही", "सुट्टी", "वाद", "अधीन", "बँक तपासणी",
    # Hinglish
    "siway", "lekin", "pending hai", "pakka nahi", "fix nahi", "chhutti", "dispute mein", "subject to",
)

ABSOLUTE_TERMS: tuple[str, ...] = (
    # English
    "guaranteed", "always", "instant", "automatically", "fixed", "zero delay", "100%", "unconditional",
    # Hindi
    "गारंटी", "गारंटीड", "हमेशा", "तुरंत", "स्वचालित", "तय", "निश्चित रूप", "बिना देरी", "निःशर्त",
    # Marathi
    "हमी", "नेहमी", "त्वरित", "आपोआप", "विलंब नाही", "नक्की", "बिनशर्त",
    # Hinglish
    "pakka", "hamesha", "turant", "guaranteed", "automatic", "bina delay", "confirm milta",
)

NEGATION_TERMS: frozenset[str] = frozenset({
    "not", "no", "never", "neither", "nor", "without", "cannot", "won't", "don't", "excludes", "excluded",
    "non-refundable", "prohibited", "denied", "नहीं", "ना", "मत", "अस्वीकार", "वर्जित", "नाही", "नको",
    "नाकारले", "nahi", "nhi", "mana", "band",
})

# Cross-script concept map enabling Hindi/Marathi/Hinglish claims to align with English clauses.
CROSS_SCRIPT_CONCEPTS: dict[str, str] = {
    # Refund / Payout
    "refund": "refund", "refunds": "refund", "payout": "refund", "payouts": "refund",
    "reimbursement": "refund", "वापसी": "refund", "रिफंड": "refund", "परतावा": "refund",
    "wapas": "refund", "waapas": "refund", "refunded": "refund",
    # Inspection / Verification
    "inspection": "inspect", "review": "inspect", "reviewed": "inspect", "verification": "inspect",
    "जांच": "inspect", "समीक्षा": "inspect", "तपासणी": "inspect", "पडताळणी": "inspect", "check": "inspect",
    # Dispute
    "dispute": "dispute", "disputes": "dispute", "flagged": "dispute", "विवाद": "dispute",
    "तक्रार": "dispute", "वाद": "dispute", "complaint": "dispute",
    # Deadline / Timeline
    "deadline": "deadline", "timeline": "deadline", "समयसीमा": "deadline", "अंतिम": "deadline",
    "मुदत": "deadline", "time": "deadline",
    # Days / Hours
    "day": "day", "days": "day", "दिन": "day", "दिवस": "day", "din": "day",
    "hour": "hour", "hours": "hour", "घंटे": "hour", "घंटा": "hour", "तास": "hour", "ghante": "hour",
    # Bank / Reconciliation
    "bank": "bank", "बैंक": "bank", "बँक": "bank",
    "reconciliation": "reconcile", "मिलान": "reconcile", "समेट": "reconcile",
    # Pending / Caveat
    "pending": "pending", "लंबित": "pending", "प्रलंबित": "pending",
    # Warranty / Return
    "warranty": "warranty", "वारंटी": "warranty", "हमीपत्र": "warranty",
    "return": "return", "returns": "return", "लौटाने": "return", "परत": "return",
    # Penalty / Fee / Charge
    "fee": "fee", "fees": "fee", "charge": "fee", "charges": "fee", "शुल्क": "fee", "फीस": "fee", "आकार": "fee",
    # Auto-renewal / Termination
    "renewal": "renewal", "renew": "renewal", "नवीनीकरण": "renewal",
    "termination": "terminate", "terminate": "terminate", "cancel": "terminate", "रद्द": "terminate",
    # Liability / Indemnity
    "liability": "liability", "दायित्व": "liability", "जबाबदारी": "liability",
    "indemnity": "indemnity", "indemnification": "indemnity", "क्षतिपूर्ति": "indemnity",
    # Money / Rupees
    "rs": "inr", "inr": "inr", "rupees": "inr", "रुपये": "inr", "रुपए": "inr", "रक्कम": "inr", "rupaye": "inr",
}


def canonicalize_concept(token: str) -> str:
    """Map English, Hindi, Marathi, and Hinglish inflections to a shared concept key."""
    low = token.lower()
    return CROSS_SCRIPT_CONCEPTS.get(low, low)
