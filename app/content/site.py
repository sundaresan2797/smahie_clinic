"""FAQ, care values, anatomy guide, visit steps and gallery content."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.content.clinic import CLINIC, DOCTOR


# --------------------------------------------------------------------------- FAQ
@dataclass(frozen=True)
class FAQ:
    question: str
    answer: tuple[str, ...]
    verified: bool = True  # False -> shows a review marker; excluded from FAQPage JSON-LD


FAQS: tuple[FAQ, ...] = (
    FAQ(
        "How can I request an appointment?",
        (
            "You can request an appointment using the online appointment form or by calling the "
            f"clinic on {CLINIC.phone_display}.",
            "An online request is not a confirmed booking. The clinic team will contact you to confirm availability.",
        ),
    ),
    FAQ(
        "Where is the clinic located?",
        (
            f"{CLINIC.name} is at {CLINIC.full_address}.",
            "You can see the map and get directions on the Contact page, or call "
            f"{CLINIC.phone_display} if you need help finding the clinic.",
        ),
    ),
    FAQ(
        "What are the consultation hours?",
        (
            f"Morning consultations are from {CLINIC.sessions[0].display} and evening "
            f"consultations are from {CLINIC.sessions[1].display}.",
            *((CLINIC.weekly_closure,) if CLINIC.weekly_closure else ()),
            "Please call the clinic to check availability on a particular day.",
        ),
    ),
    FAQ(
        "Is my appointment confirmed when I submit the online form?",
        (
            "No. Submitting the form sends a request to the clinic. Your appointment is confirmed "
            "only when the clinic team contacts you.",
        ),
    ),
    FAQ(
        "How can I contact the clinic?",
        (
            f"Call {CLINIC.phone_display} during consultation hours, or send a message using the "
            "contact form on this website.",
        ),
    ),
    FAQ(
        "Can I use this website in an emergency?",
        (
            "No. This website and its forms are not monitored for emergencies. For a serious "
            "injury or medical emergency, call 112 or 108, or go to the nearest hospital "
            "emergency department.",
        ),
    ),
    FAQ(
        "What should I bring to my appointment?",
        (
            "It can help to bring any previous medical reports, X-rays or scans, prescriptions and "
            "a list of the medicines you currently take.",
        ),
        verified=False,  # TODO(clinic): confirm this guidance
    ),
)


# --------------------------------------------------------------------------- Care values
@dataclass(frozen=True)
class Value:
    icon: str
    title: str
    text: str


VALUES: tuple[Value, ...] = (
    Value(
        "listen",
        "Individual Attention",
        "Your concerns are heard and considered in the context of your daily life and activities.",
    ),
    Value(
        "speech",
        "Clear Communication",
        "Explanations in simple, everyday language so you understand your condition and options.",
    ),
    Value(
        "movement",
        "Focus on Movement",
        "Care that keeps your comfort and everyday movement at the centre of every conversation.",
    ),
    Value(
        "support",
        "Supportive Experience",
        "A calm, respectful and welcoming setting for patients of every age.",
    ),
)


# --------------------------------------------------------------------------- Visit steps
VISIT_STEPS: tuple[tuple[str, str], ...] = (
    ("Send a request", "Use the online form or call the clinic with your preferred date and session."),
    ("We call to confirm", "The clinic team contacts you to confirm a suitable consultation time."),
    ("Your consultation", "Discuss your symptoms and have the affected area examined."),
    ("Your next steps", "Understand the findings and the options that may help you move better."),
)


# --------------------------------------------------------------------------- Anatomy guide
@dataclass(frozen=True)
class AnatomyRegion:
    key: str
    label: str
    title: str
    text: str
    everyday: tuple[str, ...]
    service_slug: str


ANATOMY: tuple[AnatomyRegion, ...] = (
    AnatomyRegion(
        "shoulder",
        "Shoulder",
        "Shoulder",
        "Shoulder discomfort can make reaching overhead, lifting or sleeping on one side "
        "uncomfortable. An examination can help understand what may be contributing.",
        ("Reaching for a shelf", "Combing hair", "Carrying bags"),
        "joint-pain-evaluation",
    ),
    AnatomyRegion(
        "spine",
        "Spine",
        "Back and Spine",
        "Back or neck pain can affect sitting, standing and everyday work. A clinical evaluation "
        "can help identify possible causes and appropriate next steps.",
        ("Sitting at a desk", "Bending to lift", "Turning your head"),
        "back-and-spine-concerns",
    ),
    AnatomyRegion(
        "hip",
        "Hip",
        "Hip",
        "Hip pain may be felt in the groin, thigh or buttock and can make walking or getting up "
        "from a chair harder. An assessment can help find the likely source.",
        ("Getting out of a chair", "Putting on shoes", "Walking longer distances"),
        "knee-and-hip-concerns",
    ),
    AnatomyRegion(
        "knee",
        "Knee",
        "Knee",
        "Knee pain can affect everyday activities such as walking and climbing stairs. A clinical "
        "evaluation can help identify possible causes.",
        ("Climbing stairs", "Squatting or sitting cross-legged", "Walking on uneven ground"),
        "knee-and-hip-concerns",
    ),
    AnatomyRegion(
        "ankle",
        "Ankle",
        "Ankle and Foot",
        "Ankle sprains or ongoing ankle pain can affect balance and walking. Assessment can help "
        "guide a safe recovery.",
        ("Walking on uneven ground", "Standing for long periods", "Running or playing sport"),
        "sports-and-movement-injuries",
    ),
)


# --------------------------------------------------------------------------- Gallery
@dataclass(frozen=True)
class GalleryItem:
    key: str
    title: str
    caption: str
    image: str | None = None  # base path under static/images without size/extension
    width: int = 0
    height: int = 0
    alt: str = ""
    layout: str = "standard"  # standard | tall | wide | wide-md (wide from tablet up)
    sizes: tuple[int, ...] = field(default_factory=tuple)
    focus: str = ""  # "" (centre-top) | "left": which part of the photo stays in view when cropped


# Web copies made by `python scripts/build_images.py gallery` from the clinic's
# photographs in app/static/images/gallary/.
_PHOTO_SIZES = (480, 800, 960)

# One tall tile followed by four standard tiles fills the grid on every screen size.
GALLERY: tuple[GalleryItem, ...] = (
    GalleryItem(
        "operating-theatre",
        "In the operating theatre",
        f"{DOCTOR.name} in the operating theatre.",
        image="gallery/operating-theatre",
        width=960,
        height=896,
        alt=f"{DOCTOR.name} in a surgical gown and protective hood in the operating theatre",
        layout="tall",
        sizes=_PHOTO_SIZES,
        focus="left",
    ),
    GalleryItem(
        "hip-course",
        "2nd National Hip Course, 2025",
        f"{DOCTOR.name} at the 2nd National Hip Course, Chennai, April 2025.",
        image="gallery/national-hip-course-2025",
        width=960,
        height=1280,
        alt=f"{DOCTOR.name} at the podium of the 2nd National Hip Course in Chennai",
        sizes=_PHOTO_SIZES,
    ),
    GalleryItem(
        "portrait-blazer",
        DOCTOR.name,
        f"{DOCTOR.name}, {DOCTOR.title}.",
        image="gallery/portrait-blazer",
        width=960,
        height=960,
        alt=f"{DOCTOR.name} in a navy blazer with arms folded",
        sizes=_PHOTO_SIZES,
    ),
    GalleryItem(
        "portrait-informal",
        "Informal portrait",
        f"{DOCTOR.name}.",
        image="gallery/portrait-informal",
        width=960,
        height=1280,
        alt=f"{DOCTOR.name} seated in a white shirt",
        sizes=_PHOTO_SIZES,
    ),
    GalleryItem(
        "portrait-white-coat",
        DOCTOR.title,
        f"{DOCTOR.name}, {DOCTOR.qualifications}.",
        image="gallery/portrait-white-coat",
        width=960,
        height=961,
        alt=f"{DOCTOR.name} in a white coat with arms folded",
        sizes=_PHOTO_SIZES,
    ),
)

# TODO(clinic): add approved photographs of the clinic itself.
GALLERY_PENDING: tuple[str, ...] = (
    "Photographs of the clinic: entrance, reception, consultation room and waiting area",
)


# --------------------------------------------------------------------------- Patient reviews
@dataclass(frozen=True)
class Review:
    name: str  # first name and initial only, for the reviewer's privacy
    highlight: str  # a sentence from the review itself, about care rather than results
    text: tuple[str, ...]  # paragraphs as written; only obvious spelling mistakes corrected
    treatment: str
    source: str = "Google"
    rating: int | None = None  # stars out of 5, as given on Google


# Reviews from the clinic's Google listing (all 5 stars), shown with Dr. Arun's approval.
REVIEWS: tuple[Review, ...] = (
    Review(
        "Abinaya P.",
        "His support gave us a lot of confidence during a difficult time.",
        (
            "My mother recently had a fall, and we consulted Dr. Arun at this clinic. He advised us to take "
            "an X-ray and clearly explained the issue based on the results. He then recommended an MRI for a "
            "detailed analysis and patiently explained the condition, treatment options, and what could happen "
            "if we did not proceed with treatment.",
            "After understanding everything clearly, we decided to go ahead with kyphoplasty surgery. Dr. Arun "
            "was extremely supportive throughout the entire process. He voluntarily took care of the insurance "
            "coordination, kept us updated on the status, and guided us at every step. His support gave us a "
            "lot of confidence during a difficult time.",
            "The surgery was done very well, and even after the surgery, he took excellent care of my mother. "
            "He frequently visited her, checked on her condition, and made sure she was recovering well.",
            "I truly appreciate Dr. Arun for his care, patience, professionalism, and support throughout the "
            "treatment. I would definitely recommend him for any orthopedic or bone-related issues. He is a "
            "very good orthopedic surgeon, and we are extremely thankful for the care he provided to my "
            "mother. 🙏",
        ),
        "Kyphoplasty",
        rating=5,
    ),
    Review(
        "James T.",
        "Very friendly and genuine person.",
        (
            "My scaphoid bone fracture was diagnosed by Dr Arun sir. My surgery was done by him. Post surgery "
            "I was happy with my recovery and I am back to my sports now. He took good time in explaining "
            "things in details and also with his care. He responds immediately. Very friendly and genuine "
            "person. I then took my mom for her ortho consultation to him. She was very happy to meet him and "
            "follow his advice.",
        ),
        "Scaphoid fracture surgery",
        rating=5,
    ),
    Review(
        "Thamizh A.",
        "He explained in detail the options of management.",
        (
            "My mother had knee pain for long time. I took her to Dr Arun sir for further treatment. He "
            "explained in detail the options of management. She was little worried about surgery. So he "
            "suggested joint injection which my mom had. After the injection her pain significantly reduced "
            "and able to walk comfortably. She was very comfortable with him. So a friendly person. I was "
            "really happy that my mom is doing better after a long time. I strongly recommend him for ortho "
            "and joint related issues.",
        ),
        "Knee pain · Joint injection",
        rating=5,
    ),
    Review(
        "Deepa A.",
        "His explanation was clear and honest, which gave us confidence in the treatment plan.",
        (
            "One of the best orthopedic surgeon we have met. Dr. Arun Selvan is kind, approachable, and takes "
            "time to understand the patient's problem. His explanation was clear and honest, which gave us "
            "confidence in the treatment plan. The clinic staff Uma also courteous and helpful. Thank you for "
            "your excellent care!",
        ),
        "Consultation",
        rating=5,
    ),
    Review(
        "Kishore M.",
        "He was very humble and took good care of my grandmother.",
        (
            "My grandmother had spine fracture. As my friend suggested I visited Dr Arun. He explained in "
            "detail about the options of treatment. He also explained like a friend about the benefits of "
            "vertebroplasty. We had the surgery done by him. He was very humble and took good care of my "
            "grandmother. She was made to walk independent the next day. She was very happy with his care.",
        ),
        "Vertebroplasty",
        rating=5,
    ),
)
