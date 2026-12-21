"""Local, explainable conversational engine. No external model or NLP API."""
import re
from collections import Counter
from datetime import datetime, timezone
from nltk.tokenize import TreebankWordTokenizer

TOKENIZER = TreebankWordTokenizer()
EMOTIONS = {
    "stressed": ["stress", "stressed", "overwhelmed", "pressure", "burnout", "deadline", "deadlines", "too much", "can't keep up", "cant keep up", "workload", "exam", "exams", "assignments"],
    "anxious": ["anxious", "anxiety", "worried", "worry", "nervous", "panic", "scared", "afraid", "overthinking", "fear", "racing thoughts"],
    "sad": ["sad", "depressed", "cry", "crying", "heartbroken", "grief", "hopeless", "upset", "unhappy", "miserable", "feel low", "empty"],
    "angry": ["angry", "rage", "furious", "annoyed", "frustrated", "mad", "hate", "irritated", "pissed"],
    "lonely": ["lonely", "alone", "isolated", "no one", "left out", "nobody", "miss my", "ignored", "disconnected"],
    "tired": ["tired", "exhausted", "sleepy", "fatigue", "drained", "no energy", "can't sleep", "cant sleep", "insomnia", "didn't sleep", "not slept", "burnt out", "worn out", "lack of sleep"],
    "confused": ["confused", "lost", "unsure", "indecisive", "don't know", "dont know", "uncertain", "can't decide", "cant decide", "what should i choose"],
    "happy": ["happy", "excited", "proud", "joy", "glad", "amazing", "great", "wonderful", "celebrate", "passed", "got selected", "got a job", "achieved", "relieved", "feeling better", "good news"]
}
INTENSITY = {"normal": 12, "happy": 5, "confused": 30, "tired": 35, "angry": 45, "sad": 50, "lonely": 50, "anxious": 55, "stressed": 55}
URGENT = re.compile(r"\b(?:kill myself|end my life|want to die|wanna die|wish i (?:was|were) dead|suicid(?:e|al)|hurt myself|harm myself|self[- ]harm|take my own life|can't go on|cant go on|don't want to live|dont want to live|better off dead)\b", re.I)
TOPICS = {
    "exams": ["exam", "exams", "test", "tests", "marks", "grades", "study", "studying", "syllabus", "college", "assignment", "assignments"],
    "work": ["work", "boss", "office", "job", "deadline", "interview", "placement", "project"],
    "relationships": ["friend", "partner", "breakup", "relationship", "girlfriend", "boyfriend", "family", "parents", "mother", "father"],
    "sleep": ["sleep", "bed", "night", "insomnia", "rest"],
    "money": ["money", "rent", "fees", "financial", "debt"],
}
ADVICE = {
    "stressed": [
        "If you want something practical, try a two-minute breathing pause, then write down just the next small task. You don't have to solve everything at once.",
        "Could you give yourself ten minutes away from the pressure? A gentle stretch, yoga if you enjoy it, or a quiet walk might help you reset.",
        "Let's make the day smaller: pick one manageable task and take a real break afterwards. A short meditation is another option if it feels right."
    ],
    "anxious": [
        "One small grounding option: notice five things you can see, four you can touch, three you can hear, two you can smell, and one you can taste. No need to rush.",
        "Try slowing down and gently lengthening your exhale if that's comfortable. Then choose the smallest thing you can do right now.",
        "It might help to step away from scrolling for a few minutes and write down what is within your control today."
    ],
    "sad": [
        "You don't need to force yourself to feel better today. Would a few lines in a journal or a quiet song feel comforting?",
        "It's okay to let feelings come and go. If there's someone you trust, sharing even a little might make this less lonely.",
        "For today, a small comforting activity and a bit of time to express what hurts may be enough."
    ],
    "angry": [
        "Before replying or making a decision, give yourself a little space. A walk or writing an unsent message can help you get the feelings out safely.",
        "Try stepping back from the situation for a moment. If it's comfortable, breathe in gently and out a little slower, then decide what you need.",
        "You can feel angry without having to act on it. Maybe take a short movement break and revisit the conversation when you feel ready."
    ],
    "lonely": [
        "A low-pressure message to someone you trust might be a good first step. Even a simple 'want to catch up?' counts.",
        "If you have the energy, being around people for a little while or spending time with a pet may feel comforting.",
        "You don't need to meet lots of people today. One meaningful connection or a small shared-interest activity is enough."
    ],
    "tired": [
        "Rest might be the kindest thing you can do right now. If you're able, give yourself a break, have some water and food, and protect your sleep tonight.",
        "You sound worn out, not lazy. Could you postpone one non-urgent task and give yourself some uninterrupted rest?",
        "Maybe today is a day for a lighter schedule and an earlier bedtime if you can manage it. You don't need to earn your rest."
    ],
    "confused": [
        "Let's untangle it: write down the options, then identify the one decision you actually need to make today.",
        "You don't need a perfect answer immediately. Try a brain dump and speak to someone who knows the situation, if that would help.",
        "Start with what you know for certain, and leave the rest open for now. One small experiment may teach you more than hours of overthinking."
    ],
    "happy": ["Enjoy this moment. You worked through things to get here, and the little victories count.", "Hold onto this little win. What song would soundtrack this moment?"],
    "normal": ["I'm listening. There's no right way to begin.", "Take your time. Tell me a little more about what's on your mind."]
}
OPENERS = {
    "stressed": ["That sounds like a lot to carry at once.", "Hmm… it makes sense that you're feeling stretched thin.", "It sounds like everything is asking for your attention at the same time.", "Yeah, when the pressure just keeps building, it can feel impossible to switch off."],
    "anxious": ["That sounds really unsettling.", "I get why your mind might keep circling around that.", "That uncertainty can feel heavy.", "Hmm… it sounds like your thoughts aren't giving you much space to breathe."],
    "sad": ["I'm sorry this has been hurting.", "Yeah… that sounds really hard.", "You don't have to put on a brave face here.", "It makes sense to feel low when you're going through something difficult."],
    "angry": ["I can see why that would get under your skin.", "That sounds frustrating.", "Hmm… it sounds like something really didn't feel fair.", "Your feelings are worth hearing, even when they're intense."],
    "lonely": ["Feeling disconnected can be really painful.", "I'm glad you said that out loud.", "That sounds like a lonely place to be.", "It makes sense to want to feel understood and included."],
    "tired": ["You sound like you've been running on empty.", "Oof… that sounds exhausting.", "It sounds like your energy has been stretched pretty far.", "Your body and mind may be asking for a quieter moment."],
    "confused": ["It's okay not to have the answer yet.", "Sounds like there are a lot of pieces to sort through.", "Hmm… that kind of uncertainty can be tiring.", "Let's take it one piece at a time."],
    "happy": ["Hey, that's lovely to hear!", "That's a moment worth celebrating.", "I'm really glad you got to experience that.", "Look at you — that's a little win worth noticing!"],
    "normal": ["I'm glad you told me.", "I'm listening.", "Okay… tell me what's been going on.", "Take your time; we can talk it through."]
}
QUESTIONS = {
    "stressed": ["What's taking up the most space in your head today?", "Is it one big thing, or a lot of smaller things piling up?", "When did the pressure start to feel too much?"],
    "anxious": ["Is there something specific you're worried might happen?", "What's the hardest part of the uncertainty?", "Is this feeling mostly in your thoughts, your body, or both?"],
    "sad": ["Do you want to tell me what happened?", "What's been the hardest part of your day?", "Has this been around for a while, or did something happen recently?"],
    "angry": ["What happened just before you started feeling this way?", "Was it more about what happened, or how you were treated?", "What would you want them to understand?"],
    "lonely": ["Are you missing someone in particular, or is it more a general feeling?", "When do you feel most disconnected?", "What kind of connection have you been craving lately?"],
    "tired": ["Have you managed to get enough sleep lately, or is it more emotional exhaustion?", "What's been taking so much out of you?", "Do you have any opportunity to rest today?"],
    "confused": ["What are the choices you're trying to sort through?", "Which part is hardest to make sense of?", "What matters most to you in this decision?"],
    "happy": ["What made today feel good?", "Tell me more — what happened?", "What's one thing you want to remember about this?"],
    "normal": ["What was your day like?", "What's on your mind right now?", "What would you like to talk about?"]
}

def now():
    return datetime.now(timezone.utc).isoformat()

def detect(text):
    clean = text.lower().replace("’", "'")
    words = TOKENIZER.tokenize(clean)
    # Keep phrase matching for natural expressions, and avoid straightforward negated emotions.
    scores = Counter()
    for emotion, phrases in EMOTIONS.items():
        for phrase in phrases:
            for m in re.finditer(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", clean):
                before = clean[max(0,m.start()-20):m.start()]
                if re.search(r"\b(?:not|never|no longer|wasn't|isn't|don't feel)\s+(?:really\s+|very\s+|that\s+)?$", before):
                    continue
                scores[emotion] += 2 if " " in phrase else 1
    # Specific improvement beats older emotions mentioned in the same sentence.
    if re.search(r"\b(?:feel(?:ing)? better|less stressed|not anxious anymore|much calmer)\b",clean):
        scores["happy"] += 5
    emotion = scores.most_common(1)[0][0] if scores else "normal"
    urgent = any(not re.search(r"\b(?:not|never|no longer|wasn't|isn't|don't want to)\s+$", clean[max(0,m.start()-25):m.start()]) for m in URGENT.finditer(clean))
    intensity = min(78, INTENSITY[emotion] + min(15, max(0, scores[emotion]-1)*4) + (8 if any(w in words for w in ["extremely","really","very","always","unbearable"]) and emotion not in ("happy","normal") else 0))
    return emotion, 95 if urgent else intensity, urgent

def topic_of(text):
    text=text.lower()
    for topic, terms in TOPICS.items():
        if any(re.search(r"\b"+re.escape(word)+r"\b",text) for word in terms): return topic
    return ""

def smooth(previous, target, urgent=False):
    if urgent: return max(85, round(previous*.2 + target*.8))
    return round(previous + max(-14, min(14, (target-previous)*.42)))

def choose(options, previous, seed=0):
    # Choose a fresh phrase using recent output history rather than pure randomness.
    options = list(options)
    for offset in range(len(options)):
        candidate = options[(seed+offset)%len(options)]
        if candidate not in previous: return candidate
    return options[seed%len(options)]

def respond(message, history, profile, previous_score):
    emotion, target, urgent = detect(message)
    text = message.lower().strip().replace("’","'")
    previous = "\n".join(x["text"] for x in history[-16:] if x["role"]=="assistant")
    users = [x for x in history if x["role"]=="user"]
    seed = len(users)
    topic = topic_of(message)
    last_emotion = next((x.get("emotion") for x in reversed(history) if x["role"]=="user" and x.get("emotion") not in ("normal","happy")), None)
    recent_user = users[-1] if users else {}
    short_followup = len(TOKENIZER.tokenize(text)) <= 16 and bool(users)
    wants_help = bool(re.search(r"\b(?:help|advice|suggest|what (?:should|can|do) i|how (?:can|do|to)|what to do|any tips|solution|recommend)\b",text))
    wants_listening = bool(re.search(r"\b(?:just listen|just want you to listen|don't want advice|no advice|need to vent|just vent|let me vent)\b",text))
    if short_followup and emotion=="normal" and last_emotion and not re.search(r"\b(?:hello|hi|hey|thanks|thank you|goodbye|new topic)\b",text):
        emotion = last_emotion
        target = INTENSITY[emotion]
    score = smooth(previous_score,target,urgent)
    if urgent:
        reply = ("I'm really sorry you're in so much pain. I'm concerned about your safety. "
                 "Are you in immediate danger or thinking you might act on these thoughts right now? "
                 "If you might hurt yourself, please contact local emergency services or go to the nearest emergency department now. "
                 "If possible, reach out to someone you trust who can stay with you. You deserve real support from a person who can be there with you. "
                 "I'm an AI, not an emergency service.")
        return reply,emotion,score,True
    previous_urgent = bool(users and users[-1].get("urgent"))
    if previous_urgent and not re.search(r"\b(?:i am safe|i'm safe|im safe|safe now|not in danger)\b",text):
        reply="Thank you for sharing that with me. I want to check on your safety before we move on — are you somewhere safe right now? If you feel you may hurt yourself, please contact local emergency services or someone who can stay with you."
        return reply,emotion,score,True
    if re.fullmatch(r"(?:hi|hello|hey|hey there|good morning|good evening)[!. ]*",text):
        name=(profile.get("name") or "").split(" ")[0]
        reply=f"Hey{', '+name if name else ''}! It's nice to hear from you. How has your day been so far?"
        return reply,"normal",score,False
    if re.fullmatch(r"(?:thanks|thank you|thankyou|ty|thank u)(?: so much)?[!. ]*",text):
        return choose(["You're welcome. Take things one step at a time.","Of course. I'm glad you shared that with me.","You're doing something worthwhile by taking care of yourself."],previous,seed),emotion,score,False
    if re.search(r"\b(?:who are you|are you (?:real|human|a person)|what are you)\b",text):
        return "I'm a local AI wellbeing companion, not a real person or a therapist. I can listen, help you reflect, and offer small practical ideas when you want them.",emotion,score,False
    if wants_listening:
        return choose(["Okay. No advice — just space to talk. What's been happening?","Absolutely. You don't have to fix anything right now. Say whatever you need to say.","I hear you. Let's leave solutions aside for a bit."],previous,seed),emotion,score,False
    opener = choose(OPENERS[emotion],previous,seed)
    question = choose(QUESTIONS[emotion],previous,seed)
    if topic and emotion not in ("normal","happy"):
        context = {"exams":"School and exam pressure can be particularly difficult when everything feels important.", "work":"Work and deadlines can take a lot out of you.", "relationships":"Relationships can bring up complicated feelings, especially when someone matters to you.", "sleep":"Not feeling rested can make the rest of your day harder.", "money":"Money worries can feel especially hard because they're tied to everyday security."}[topic]
        if context not in previous: opener += " " + context
    # First hear the user; on follow-up or explicit advice request offer targeted steps.
    prior_listen = any("just listen" in x["text"].lower() or "no advice" in x["text"].lower() for x in users[-2:])
    same = recent_user.get("emotion")==emotion or (short_followup and last_emotion==emotion)
    help_now = wants_help or (same and emotion not in ("normal","happy") and not prior_listen)
    if emotion=="happy":
        reply = opener + " " + choose(ADVICE["happy"],previous,seed)
    elif help_now and emotion!="normal":
        advice=choose(ADVICE[emotion],previous,seed)
        reply=opener+"\n\n"+advice
        # Optional very limited personalization
        songs=profile.get("songs","").strip(); hobbies=profile.get("hobbies","").strip(); food=profile.get("food","").strip()
        if emotion=="sad" and songs and "comforting song" not in previous and seed%3==0:
            reply += f" If you'd like, a comforting song you enjoy, like {songs[:90]}, could be an option."
        elif emotion=="lonely" and hobbies and seed%3==0:
            reply += f" A low-pressure activity related to {hobbies[:90]} might offer some connection."
        elif emotion=="tired" and food and seed%3==0:
            reply += f" A familiar meal you enjoy, perhaps {food[:90]}, is one way to be kind to yourself."
        if topic=="exams" and emotion in ("stressed","anxious") and "25-minute" not in previous:
            reply=opener+"\n\nTry choosing one subject, setting a 25-minute study block, and taking a short break afterwards. If you’re feeling tense, a brief breathing pause before you begin may help."
        if seed%2==0: reply += "\n\nDoes one of those feel manageable?"
    elif same and prior_listen:
        reply=opener+" There's no pressure to work out a solution."
    elif emotion=="normal" and wants_help:
        reply="We can work through it together. What would you most like to change or make easier right now?"
    elif emotion=="normal" and len(text.split())>4:
        reply=opener+" "+choose(["What part of that is sticking with you most?","How did you feel about how it went?","What would you like me to understand about it?"],previous,seed)
    else:
        reply=opener+" "+question
    if score>=85 and not urgent:
        reply += "\n\nIf these feelings are becoming difficult to manage, you might reach out to someone you trust or a qualified mental health professional."
    return reply,emotion,score,False

def analyze_text(text):
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    if len(lines)==1:
        lines=[x.strip() for x in re.split(r"(?<=[.!?])\s+",lines[0]) if x.strip()]
    lines=lines[:100]
    results=[detect(line) for line in lines]
    counts=Counter(r[0] for r in results)
    score=round(sum(r[1] for r in results)/max(1,len(results)))
    urgent=any(r[2] for r in results)
    return {"counts":dict(counts),"dominant":counts.most_common(1)[0][0] if counts else "normal","target":max(85,score) if urgent else score,"urgent":urgent,"segments":len(lines)}
