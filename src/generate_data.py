"""
Generate noisy STT-style training and dev data for PII NER.
Intentionally includes challenging patterns to prevent perfect baseline scores.
"""
import json
import random
from typing import List, Dict, Tuple

# Noisy STT patterns
FILLERS = ["uh", "um", "like", "you know", "so", "actually", "basically", "hmm", "well", "ah", "er", "kind of", "sort of"]
CORRECTIONS = ["wait", "sorry", "I mean", "no sorry", "hold on", "let me correct that", "actually no", "my bad", "oops"]
HESITATIONS = ["uhh", "umm", "errr", "ahhh", "lets see", "give me a second"]
DISCOURSE_MARKERS = ["yeah", "okay", "right", "see", "look", "listen", "alright", "you see"]
REPETITIONS = ["again", "repeat that", "one more time", "slowly"]
BACKGROUND_NOISE = ["inaudible", "static", "muffled", "crosstalk"]

# Names
FIRST_NAMES = [
    "Ramesh", "Priya", "Amit", "Anjali", "Rajesh", "Sneha", "Vikram", "Pooja",
    "Suresh", "Kavita", "Arun", "Divya", "Manoj", "Neha", "Kiran", "Meera",
    "Ravi", "Lakshmi", "Deepak", "Sanjana", "Rohan", "Anita", "Nikhil", "Swati",
    "Arjun", "Rekha", "Sachin", "Geeta", "Aditya", "Sunita", "Vishal", "Shweta",
    "Prakash", "Asha", "Naveen", "Ritu", "Gaurav", "Sangeeta", "Akash", "Nisha",
    "John", "Mary", "David", "Sarah", "Michael", "Emily", "James", "Lisa",
    "Robert", "Jennifer", "William", "Patricia", "Richard", "Linda", "Thomas", "Susan",
    "Chris", "Alex", "Sam", "Jordan", "Taylor", "Morgan", "Casey", "Riley",
    "Kumar", "Singh", "Patel", "Shah"  # Common last names that could be first names
]

LAST_NAMES = [
    "Sharma", "Kumar", "Singh", "Patel", "Gupta", "Verma", "Reddy", "Mehta",
    "Joshi", "Nair", "Iyer", "Rao", "Desai", "Shah", "Chandra", "Agarwal",
    "Malhotra", "Kapoor", "Sinha", "Pillai", "Pandey", "Kulkarni", "Chopra", "Bansal",
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia",
    "Wilson", "Anderson", "Taylor", "Thomas", "Moore", "Jackson", "Martin", "Lee",
    "Chen", "Kim", "Nguyen", "Lopez", "Martinez", "Rodriguez", "Hernandez", "Gonzalez"
]

# Add common words that could be confused with names
CONFUSING_WORDS = ["Call", "May", "June", "Mark", "Will", "Grace", "Hope", "Faith"]

# Cities
INDIAN_CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad", "Kolkata", "Pune",
    "Ahmedabad", "Jaipur", "Surat", "Lucknow", "Kanpur", "Nagpur", "Indore",
    "Coimbatore", "Kochi", "Visakhapatnam", "Bhopal", "Patna", "Vadodara",
    "Gurgaon", "Noida", "Chandigarh", "Thiruvananthapuram", "Mysore", "Guwahati"
]

US_CITIES = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
    "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Seattle",
    "Boston", "Denver", "Portland", "Atlanta", "Miami", "Detroit", "Minneapolis",
    "Nashville", "Las Vegas", "Orlando", "Charlotte", "Sacramento"
]

OTHER_CITIES = [
    "London", "Paris", "Tokyo", "Sydney", "Toronto", "Dubai", "Singapore",
    "Berlin", "Amsterdam", "Barcelona", "Rome", "Hong Kong"
]

# Confusing city names (look like common words)
CONFUSING_CITIES = [
    "Reading", "Bath", "Mobile", "Lima", "Paris", "China", "Washington",
    "Corona", "Aurora", "Florence", "Madison", "Lincoln", "Franklin"
]

CITIES = INDIAN_CITIES + US_CITIES + OTHER_CITIES + CONFUSING_CITIES

# Locations (more generic than cities)
LOCATIONS = [
    "the airport", "the mall", "the hospital", "the bank", "the station",
    "the office", "downtown", "the hotel", "the restaurant", "the park",
    "central square", "the market", "the shopping center", "near the bridge",
    "by the lake", "main street", "the business district", "the train station",
    "the subway", "the parking lot", "the convention center", "the library",
    "city hall", "the post office", "the university", "the stadium",
    "the coffee shop", "the gym", "the pharmacy", "the gas station"
]

# Ambiguous locations (could be confused with other entities or common phrases)
AMBIGUOUS_LOCATIONS = [
    "uptown", "midtown", "downtown", "the center", "nearby", "the plaza",
    "the square", "the corner", "the building", "the area", "the region"
]

ALL_LOCATIONS = LOCATIONS + AMBIGUOUS_LOCATIONS

# Email domains
EMAIL_DOMAINS = [
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "company.com", 
    "work.in", "email.com", "protonmail.com", "icloud.com", "live.com",
    "rediffmail.com", "zoho.com", "mail.com"
]

# Alternative number spellings (common STT errors)
NUMBER_VARIANTS = {
    '0': ['zero', 'oh', 'o'],
    '1': ['one', 'won'],
    '2': ['two', 'too', 'to'],
    '4': ['four', 'for', 'fore'],
    '8': ['eight', 'ate'],
}


def number_to_words(n: int, use_variants: bool = False) -> str:
    """Convert a single digit to words, optionally using STT variants."""
    digits = {
        '0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four',
        '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine'
    }
    
    digit_str = str(n)
    
    # Use variants for realism (oh instead of zero, etc.)
    if use_variants and digit_str in NUMBER_VARIANTS and random.random() < 0.3:
        return random.choice(NUMBER_VARIANTS[digit_str])
    
    return digits.get(digit_str, str(n))


def generate_credit_card(noisy: bool = True) -> Tuple[str, int, int]:
    """Generate a credit card number with optional noise and variations."""
    # Generate 4 groups of 4 digits
    groups = [f"{random.randint(1000, 9999)}" for _ in range(4)]
    
    noise_type = random.random()
    
    if noisy and noise_type < 0.25:
        # Fully spelled out with variants
        parts = []
        for g in groups:
            parts.append(" ".join([number_to_words(int(d), use_variants=True) for d in g]))
        text = " ".join(parts)
    elif noisy and noise_type < 0.40:
        # Mixed: some spelled, some numeric
        parts = []
        for g in groups:
            if random.random() < 0.5:
                parts.append(" ".join([number_to_words(int(d), use_variants=True) for d in g]))
            else:
                parts.append(g)
        text = " ".join(parts)
    elif noisy and noise_type < 0.50:
        # Grouped differently (e.g., "first four digits are...")
        text = " ".join(groups)
    elif noisy and noise_type < 0.60:
        # Numeric with varied spacing
        if random.random() < 0.5:
            text = "".join(groups)  # No spaces - harder to detect
        else:
            text = " ".join(groups)
    elif noisy and noise_type < 0.70:
        # With filler or hesitation inside
        parts = []
        for i, g in enumerate(groups):
            if i == 2 and random.random() < 0.3:
                parts.append(random.choice(FILLERS))
            parts.append(" ".join([number_to_words(int(d), use_variants=True) for d in g]) if random.random() < 0.5 else g)
        text = " ".join(parts)
    elif noisy and noise_type < 0.85:
        # Interrupted/corrected
        wrong_group = f"{random.randint(1000, 9999)}"
        correct_groups = groups[:3]
        text = f"{wrong_group} {random.choice(CORRECTIONS)} {' '.join([' '.join([number_to_words(int(d), use_variants=True) for d in g]) for g in groups])}"
    else:
        # Last 4 digits only (partial mention)
        last_four = groups[3]
        text = " ".join([number_to_words(int(d), use_variants=True) for d in last_four])
    
    start = 0
    end = len(text)
    return text, start, end


def generate_phone(noisy: bool = True) -> Tuple[str, int, int]:
    """Generate a 10-digit phone number with optional noise and variations."""
    digits = "".join([str(random.randint(0, 9)) for _ in range(10)])
    
    noise_type = random.random()
    
    if noisy and noise_type < 0.30:
        # Fully spelled out with variants and potential fillers
        words = [number_to_words(int(d), use_variants=True) for d in digits]
        # Add filler at random position
        if random.random() < 0.4:
            insert_pos = random.randint(3, 7)
            words.insert(insert_pos, random.choice(FILLERS + HESITATIONS))
        text = " ".join(words)
    elif noisy and noise_type < 0.45:
        # Mixed spelled and numeric with variants
        words = []
        for i, d in enumerate(digits):
            if random.random() < 0.6:
                words.append(number_to_words(int(d), use_variants=True))
            else:
                words.append(d)
        text = " ".join(words)
    elif noisy and noise_type < 0.60:
        # Numeric with varied formatting
        formats = [
            digits,  # No spaces
            f"{digits[:3]} {digits[3:6]} {digits[6:]}",  # Standard grouping
            f"{digits[:5]} {digits[5:]}",  # Non-standard grouping
            f"{digits[:2]} {digits[2:5]} {digits[5:8]} {digits[8:]}",  # Another variant
            f"{digits[:3]}-{digits[3:6]}-{digits[6:]}",  # With dashes (STT might say "dash")
        ]
        text = random.choice(formats)
        # Replace dash with word "dash" sometimes
        if "-" in text and random.random() < 0.5:
            text = text.replace("-", " dash ")
    elif noisy and noise_type < 0.75:
        # With correction/false start
        wrong_digits = "".join([str(random.randint(0, 9)) for _ in range(3)])
        correct_words = [number_to_words(int(d), use_variants=True) for d in digits[:3]]
        rest_words = [number_to_words(int(d), use_variants=True) for d in digits[3:]]
        text = f"{wrong_digits} {random.choice(CORRECTIONS)} {' '.join(correct_words)} {' '.join(rest_words)}"
    elif noisy and noise_type < 0.85:
        # Partial/truncated (only last 4 digits mentioned)
        last_four = digits[6:]
        words = [number_to_words(int(d), use_variants=True) for d in last_four]
        text = " ".join(words)
    elif noisy and noise_type < 0.92:
        # With area code mention
        area_code = digits[:3]
        rest = digits[3:]
        text = f"area code {area_code} then {' '.join([number_to_words(int(d), use_variants=True) for d in rest])}"
    else:
        # Repeated digit patterns (realistic for actual phone numbers)
        # e.g., "triple five then double two"
        text = " ".join([number_to_words(int(d), use_variants=True) for d in digits])
        # Sometimes mention repetition
        if digits[0] == digits[1] == digits[2]:
            text = f"triple {number_to_words(int(digits[0]), use_variants=True)} {' '.join([number_to_words(int(d), use_variants=True) for d in digits[3:]])}"
        elif digits[0] == digits[1]:
            text = f"double {number_to_words(int(digits[0]), use_variants=True)} {' '.join([number_to_words(int(d), use_variants=True) for d in digits[2:]])}"
    
    start = 0
    end = len(text)
    return text, start, end


def generate_email(name: str = None) -> Tuple[str, int, int]:
    """Generate an email address in STT format with variations."""
    if name is None:
        first = random.choice(FIRST_NAMES).lower()
        last = random.choice(LAST_NAMES).lower()
    else:
        parts = name.lower().split()
        first = parts[0] if len(parts) > 0 else "user"
        last = parts[1] if len(parts) > 1 else "name"
    
    domain = random.choice(EMAIL_DOMAINS)
    
    # Variations in STT format
    noise_type = random.random()
    
    if noise_type < 0.30:
        # Standard: "john dot smith at gmail dot com"
        text = f"{first} dot {last} at {domain.replace('.', ' dot ')}"
    elif noise_type < 0.45:
        # With underscore: "john underscore smith at..."
        text = f"{first} underscore {last} at {domain.replace('.', ' dot ')}"
    elif noise_type < 0.55:
        # Just first name or with numbers
        num = random.randint(1, 999)
        text = f"{first} {num} at {domain.replace('.', ' dot ')}"
    elif noise_type < 0.65:
        # With period spelled differently
        text = f"{first} point {last} at {domain.replace('.', ' dot ')}"
    elif noise_type < 0.75:
        # With correction
        wrong_domain = random.choice(EMAIL_DOMAINS)
        text = f"{first} dot {last} at {wrong_domain.split('.')[0]} {random.choice(CORRECTIONS)} {domain.replace('.', ' dot ')}"
    elif noise_type < 0.85:
        # With hyphen/dash
        text = f"{first} dash {last} at {domain.replace('.', ' dot ')}"
    elif noise_type < 0.92:
        # Initial + last name
        initial = first[0]
        text = f"{initial} dot {last} at {domain.replace('.', ' dot ')}"
    else:
        # Spelled out character by character (partial)
        # e.g., "j o h n at gmail dot com"
        spelled_first = " ".join(list(first)[:4])  # First few chars
        text = f"{spelled_first} at {domain.replace('.', ' dot ')}"
    
    start = 0
    end = len(text)
    return text, start, end


def generate_person_name() -> Tuple[str, int, int]:
    """Generate a person name with potential variations."""
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    
    variation = random.random()
    
    if variation < 0.10:
        # Just first name (ambiguous - is it a name or just a word?)
        name = first
    elif variation < 0.15:
        # With middle initial
        middle = random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        name = f"{first} {middle} {last}"
    elif variation < 0.20:
        # With title (Mr., Mrs., Dr.)
        title = random.choice(["mr", "mrs", "ms", "dr"])
        name = f"{title} {first} {last}"
    elif variation < 0.25:
        # Reversed (Last, First)
        name = f"{last} {first}"
    else:
        name = f"{first} {last}"
    
    return name, 0, len(name)


def generate_date() -> Tuple[str, int, int]:
    """Generate a date in various formats with noise and STT variations."""
    months_full = ['january', 'february', 'march', 'april', 'may', 'june', 
                   'july', 'august', 'september', 'october', 'november', 'december']
    months_short = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                    'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
    
    day = random.randint(1, 28)
    month_idx = random.randint(0, 11)
    year = random.randint(2015, 2025)
    
    noise_type = random.random()
    
    if noise_type < 0.15:
        # Full month name with day and year
        text = f"{months_full[month_idx]} {day} {year}"
    elif noise_type < 0.25:
        # Short month name
        text = f"{day} {months_short[month_idx]} {year}"
    elif noise_type < 0.35:
        # Slash format spelled out
        month_num = month_idx + 1
        text = f"{month_num} slash {day} slash {year}"
    elif noise_type < 0.45:
        # Year spelled out (twenty twenty one, etc.)
        if year >= 2020:
            year_text = f"twenty twenty {year - 2020}" if year > 2020 else "twenty twenty"
        else:
            year_text = str(year)
        text = f"{months_short[month_idx]} {day} {year_text}"
    elif noise_type < 0.55:
        # Numeric with slashes (year abbreviated)
        year_short = year % 100
        text = f"{month_idx + 1}/{day}/{year_short}"
    elif noise_type < 0.65:
        # With correction or hesitation
        wrong_day = random.randint(1, 28)
        text = f"{months_short[month_idx]} {wrong_day} {random.choice(CORRECTIONS)} {day}"
    elif noise_type < 0.75:
        # Ordinal numbers (first, second, third, etc.)
        ordinals = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth",
                   21: "twenty first", 22: "twenty second", 23: "twenty third"}
        day_text = ordinals.get(day, f"{day}th")
        text = f"{day_text} of {months_full[month_idx]} {year}"
    elif noise_type < 0.85:
        # Partial date (month and year only)
        text = f"{months_full[month_idx]} {year}"
    elif noise_type < 0.92:
        # Day of week + date (STT might capture)
        dow = random.choice(["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])
        text = f"{dow} {months_short[month_idx]} {day}"
    else:
        # Written out with "the" 
        text = f"the {day} of {months_full[month_idx]}"
    
    return text, 0, len(text)


def add_noise(text: str) -> str:
    """Add STT-style noise to text - fillers, hesitations, discourse markers."""
    noise_count = 0
    
    # Maybe add filler at beginning
    if random.random() < 0.25:
        text = f"{random.choice(FILLERS + HESITATIONS + DISCOURSE_MARKERS)} {text}"
        noise_count += 1
    
    # Maybe add filler in the middle
    if random.random() < 0.2 and len(text.split()) > 5:
        words = text.split()
        insert_pos = random.randint(2, len(words) - 2)
        words.insert(insert_pos, random.choice(FILLERS))
        text = " ".join(words)
        noise_count += 1
    
    # Maybe add filler at end
    if random.random() < 0.2:
        text = f"{text} {random.choice(FILLERS + DISCOURSE_MARKERS)}"
        noise_count += 1
    
    # Occasionally add repeated words (disfluency)
    if random.random() < 0.1 and len(text.split()) > 3:
        words = text.split()
        repeat_pos = random.randint(1, len(words) - 1)
        words.insert(repeat_pos, words[repeat_pos - 1])
        text = " ".join(words)
    
    return text


def generate_utterance(utt_id: int) -> Dict:
    """Generate a single noisy STT utterance with PII entities."""
    
    # Massively expanded template set with realistic conversation patterns
    templates = [
        # Standard patterns
        "my credit card number is {CREDIT_CARD} and my email is {EMAIL}",
        "call me on {PHONE} i live in {CITY}",
        "i am {PERSON_NAME} my phone is {PHONE}",
        "my name is {PERSON_NAME} and i live in {CITY}",
        "you can reach me at {EMAIL} or call {PHONE}",
        "{PERSON_NAME} from {CITY} card number {CREDIT_CARD}",
        "my appointment is on {DATE} at {LOCATION}",
        "contact {PERSON_NAME} at {EMAIL} on {DATE}",
        "i will be in {CITY} on {DATE}",
        "{PERSON_NAME} lives in {CITY} email {EMAIL}",
        "my card is {CREDIT_CARD} expires {DATE}",
        "call {PERSON_NAME} on {PHONE} regarding {DATE} appointment",
        "meeting at {LOCATION} in {CITY} on {DATE}",
        "my details are {PERSON_NAME} {PHONE} {EMAIL}",
        "i work in {CITY} at {LOCATION}",
        "card ending {CREDIT_CARD} name {PERSON_NAME}",
        "reach me at {PHONE} or {EMAIL} anytime",
        "{PERSON_NAME} will visit {LOCATION} on {DATE}",
        "my phone number is {PHONE} i stay in {CITY}",
        "email me at {EMAIL} my name is {PERSON_NAME}",
        
        # More challenging patterns
        "transfer to account {CREDIT_CARD} for {PERSON_NAME}",
        "visiting {CITY} next week meeting {PERSON_NAME} on {DATE}",
        "the card number that would be {CREDIT_CARD}",
        "caller id shows {PHONE} from {CITY}",
        "send invoice to {EMAIL} attention {PERSON_NAME}",
        "appointment scheduled {DATE} at {LOCATION} for {PERSON_NAME}",
        "contact information {PHONE} {EMAIL} location {CITY}",
        "traveling from {CITY} to {CITY} on {DATE}",
        "name on card is {PERSON_NAME} number {CREDIT_CARD}",
        "office in {CITY} near {LOCATION}",
        "call back number {PHONE} name {PERSON_NAME}",
        "payment card {CREDIT_CARD} valid until {DATE}",
        "registered email {EMAIL} phone {PHONE}",
        "deliver to {LOCATION} in {CITY} contact {PERSON_NAME}",
        "verification code sent to {PHONE} and {EMAIL}",
        
        # Ambiguous/tricky patterns
        "that is {PERSON_NAME} calling from {PHONE}",
        "booking for {PERSON_NAME} party of two on {DATE}",
        "staying at hotel in {CITY} room booked under {PERSON_NAME}",
        "mailing address {CITY} {LOCATION}",
        "card verification {CREDIT_CARD} name {PERSON_NAME} expiry {DATE}",
        
        # More natural conversation patterns
        "hi i need to update my phone number to {PHONE}",
        "the email on file should be {EMAIL} for {PERSON_NAME}",
        "i moved to {CITY} last {DATE}",
        "can you send that to {EMAIL} please",
        "my callback number is {PHONE} thanks",
        "billing address is {LOCATION} {CITY}",
        "reservation for {PERSON_NAME} on {DATE}",
        "charge it to card {CREDIT_CARD}",
        "i am located in {CITY} at {LOCATION}",
        "account holder {PERSON_NAME} phone {PHONE} email {EMAIL}",
        
        # With questions/context
        "is this {PHONE} the right number for {PERSON_NAME}",
        "does {PERSON_NAME} still live in {CITY}",
        "what is the email again is it {EMAIL}",
        "my card on file ending in {CREDIT_CARD}",
        "update contact to {PHONE} and {EMAIL}",
        "shipping to {PERSON_NAME} at {LOCATION} in {CITY}",
        "payment method {CREDIT_CARD} expiration {DATE}",
        "can you confirm {EMAIL} for {PERSON_NAME}",
        
        # More complex multi-entity patterns
        "{PERSON_NAME} will arrive in {CITY} on {DATE} contact at {PHONE}",
        "customer {PERSON_NAME} card {CREDIT_CARD} phone {PHONE}",
        "send receipt to {EMAIL} for purchase on {DATE}",
        "account number {CREDIT_CARD} belongs to {PERSON_NAME} in {CITY}",
        "meeting {PERSON_NAME} at {LOCATION} on {DATE} call {PHONE}",
        "payment from {PERSON_NAME} card {CREDIT_CARD} date {DATE}",
        "contact details {PERSON_NAME} {PHONE} {EMAIL} {CITY}",
        "reservation {DATE} for {PERSON_NAME} at {LOCATION}",
        
        # Incomplete/interrupted patterns (realistic STT)
        "the number is {PHONE} and",
        "email address {EMAIL} or",
        "card number {CREDIT_CARD} for",
        "arriving on {DATE} from {CITY}",
        "{PERSON_NAME} at {PHONE} regarding",
        "location is {CITY} {LOCATION} where",
        
        # With discourse markers
        "so my email is {EMAIL} and i live in {CITY}",
        "okay the card is {CREDIT_CARD} expiring {DATE}",
        "yeah i am {PERSON_NAME} from {CITY}",
        "well my phone number would be {PHONE}",
        "alright send it to {EMAIL} on {DATE}",
    ]
    
    template = random.choice(templates)
    
    # Build the text by replacing placeholders
    result_text = ""
    entities = []
    
    # Create a city instance to reuse (avoid lambda capturing issue)
    city_choice = random.choice(CITIES)
    location_choice = random.choice(LOCATIONS)
    
    placeholders = [
        ("{CREDIT_CARD}", "CREDIT_CARD", generate_credit_card),
        ("{PHONE}", "PHONE", generate_phone),
        ("{EMAIL}", "EMAIL", lambda: generate_email()),
        ("{PERSON_NAME}", "PERSON_NAME", generate_person_name),
        ("{DATE}", "DATE", generate_date),
        ("{CITY}", "CITY", lambda: (city_choice, 0, len(city_choice))),
        ("{LOCATION}", "LOCATION", lambda: (location_choice, 0, len(location_choice))),
    ]
    
    # Process template
    remaining_text = template
    
    while remaining_text:
        # Find the next placeholder
        next_placeholder = None
        next_pos = len(remaining_text)
        next_label = None
        next_generator = None
        
        for placeholder, label, generator in placeholders:
            pos = remaining_text.find(placeholder)
            if pos != -1 and pos < next_pos:
                next_pos = pos
                next_placeholder = placeholder
                next_label = label
                next_generator = generator
        
        if next_placeholder is None:
            # No more placeholders
            result_text += remaining_text
            break
        
        # Add text before placeholder
        result_text += remaining_text[:next_pos]
        
        # Generate entity
        entity_text, _, _ = next_generator()
        entity_start = len(result_text)
        result_text += entity_text
        entity_end = len(result_text)
        
        # Record entity
        entities.append({
            "start": entity_start,
            "end": entity_end,
            "label": next_label
        })
        
        # Continue after placeholder
        remaining_text = remaining_text[next_pos + len(next_placeholder):]
    
    # Add noise (this may add text before/after, affecting entity positions)
    # We need to handle this carefully
    noise_prefix = ""
    noise_suffix = ""
    noise_offset = 0
    
    # Add noise at beginning
    if random.random() < 0.25:
        noise_prefix = f"{random.choice(FILLERS + HESITATIONS + DISCOURSE_MARKERS)} "
        noise_offset = len(noise_prefix)
    
    # Add noise at end  
    if random.random() < 0.2:
        noise_suffix = f" {random.choice(FILLERS + DISCOURSE_MARKERS)}"
    
    # Adjust entity positions if we added prefix
    if noise_offset > 0:
        for entity in entities:
            entity["start"] += noise_offset
            entity["end"] += noise_offset
    
    result_text = noise_prefix + result_text + noise_suffix
    
    # Lowercase everything (STT style)
    result_text = result_text.lower()
    
    return {
        "id": f"utt_{utt_id:04d}",
        "text": result_text,
        "entities": entities
    }


def generate_dataset(num_examples: int, start_id: int = 1) -> List[Dict]:
    """Generate a dataset of noisy STT utterances."""
    dataset = []
    
    # Generate regular examples (85% of data)
    num_regular = int(num_examples * 0.85)
    for i in range(num_regular):
        utt = generate_utterance(start_id + i)
        dataset.append(utt)
    
    # Add some examples with NO entities (10% - to test false positives)
    num_no_entities = int(num_examples * 0.10)
    for i in range(num_no_entities):
        no_entity_templates = [
            "i need help with my account",
            "can you transfer me to customer service",
            "what are your business hours",
            "i want to speak to a supervisor",
            "this is regarding my recent purchase",
            "i have a question about billing",
            "could you please help me",
            "i am calling about my order",
            "when will my package arrive",
            "thank you for your assistance",
            "i would like to make a complaint",
            "can you check the status for me",
            "this is about the service i received",
            "i need to update my information",
            "how do i reset my password",
            "what is the procedure for returns",
            "i am not satisfied with the service",
            "can you connect me to technical support",
            "is there a manager available",
            "i want to cancel my subscription",
            "how long will this take",
            "what are my options here",
            "i need clarification on something",
            "this is a follow up call",
            "i have been waiting for too long",
            "can someone assist me please",
            "i received an error message",
            "the website is not working",
            "i forgot my username",
            "where can i find that information",
        ]
        text = random.choice(no_entity_templates)
        # Add some noise
        if random.random() < 0.3:
            text = f"{random.choice(FILLERS)} {text}"
        if random.random() < 0.2:
            text = f"{text} {random.choice(DISCOURSE_MARKERS)}"
        dataset.append({
            "id": f"utt_{start_id + num_regular + i:04d}",
            "text": text.lower(),
            "entities": []
        })
    
    # Add some ambiguous examples (5% - harder cases)
    num_ambiguous = num_examples - num_regular - num_no_entities
    for i in range(num_ambiguous):
        # Examples with confusing context
        ambiguous_templates = [
            f"call me in {random.choice(['may', 'june', 'march'])}",  # month vs. verb
            f"will {random.choice(FIRST_NAMES[:10])} be available",  # Will as name vs modal
            f"i live near {random.choice(['the park', 'downtown', 'the station'])}",  # vague location
            f"my card number",  # incomplete info
            f"email is",  # incomplete
            f"the number is",  # ambiguous
        ]
        text = random.choice(ambiguous_templates)
        if random.random() < 0.3:
            text = f"{random.choice(FILLERS + HESITATIONS)} {text}"
        dataset.append({
            "id": f"utt_{start_id + num_regular + num_no_entities + i:04d}",
            "text": text.lower(),
            "entities": []  # These are tricky - no clear entities
        })
    
    # Shuffle to mix everything
    random.shuffle(dataset)
    
    return dataset


def main():
    # Generate training data (800 examples) with seed 42
    print("Generating training data...")
    random.seed(42)
    train_data = generate_dataset(800, start_id=1)
    
    # Generate dev data (150 examples) with different seed
    print("Generating dev data...")
    random.seed(123)  # Different seed for different distribution
    dev_data = generate_dataset(150, start_id=10001)
    
    # Generate test data (50 examples) with another different seed
    print("Generating test data...")
    random.seed(456)  # Yet another seed for test
    test_data = generate_dataset(50, start_id=20001)
    
    # Save train
    with open("data/train.jsonl", "w", encoding="utf-8") as f:
        for item in train_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    
    # Save dev
    with open("data/dev.jsonl", "w", encoding="utf-8") as f:
        for item in dev_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    
    # Save test (remove entities for test file)
    with open("data/test.jsonl", "w", encoding="utf-8") as f:
        for item in test_data:
            test_item = {"id": item["id"], "text": item["text"]}
            f.write(json.dumps(test_item, ensure_ascii=False) + "\n")
    
    print(f"Generated {len(train_data)} training examples (seed=42)")
    print(f"Generated {len(dev_data)} dev examples (seed=123)")
    print(f"Generated {len(test_data)} test examples (seed=456)")
    
    # Show a few examples from each set
    print("\nSample training examples:")
    for i in range(2):
        print(f"\n{i+1}. {train_data[i]['text']}")
        print(f"   Entities: {train_data[i]['entities']}")
    
    print("\nSample dev examples:")
    for i in range(2):
        print(f"\n{i+1}. {dev_data[i]['text']}")
        print(f"   Entities: {dev_data[i]['entities']}")


if __name__ == "__main__":
    main()
