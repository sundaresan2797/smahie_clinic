"""Single source of truth for clinic and doctor facts.

Only information confirmed by the clinic belongs here. Anything still awaiting
confirmation is `None` / empty and marked `TODO(clinic)`; templates hide empty
values and (only when SHOW_REVIEW_MARKERS=true) list them as "to be confirmed".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from urllib.parse import quote_plus


@dataclass(frozen=True)
class ConsultationSession:
    key: str
    label: str
    start: time
    end: time
    display: str

    def slots(self, step_minutes: int = 30) -> list[str]:
        """Preferred-time options, ending 30 minutes before the session closes."""
        out: list[str] = []
        minutes = self.start.hour * 60 + self.start.minute
        last = self.end.hour * 60 + self.end.minute - 30
        while minutes <= last:
            out.append(f"{minutes // 60:02d}:{minutes % 60:02d}")
            minutes += step_minutes
        return out


@dataclass(frozen=True)
class Clinic:
    name: str
    tagline: str
    pillars: tuple[str, ...]
    locality: str
    area: str
    city: str
    state: str
    country: str
    country_code: str
    phone_e164: str
    phone_display: str
    sessions: tuple[ConsultationSession, ...]
    street_address: str | None = None
    postal_code: str | None = None
    # Optional exact Google Maps link. Without it, map links search for the
    # clinic's name and address, which finds its Google listing.
    maps_url: str | None = None
    # Optional direct link to the clinic's Google reviews (from its Google
    # Business Profile). Without it, "Read all reviews on Google" opens the
    # clinic's Google listing, which has a Reviews tab.
    google_reviews_url: str | None = None
    # ---- awaiting confirmation -------------------------------------------
    email: str | None = None
    whatsapp_e164: str | None = None
    whatsapp_confirmed: bool = False
    consultation_days: str | None = None
    consultation_fee: str | None = None

    weekly_closure: str | None = None

    @property
    def short_location(self) -> str:
        return f"{self.locality}, {self.area}, {self.city}"

    @property
    def full_address(self) -> str:
        """4th Cross St, ..., Perungudi, Chennai, Tamil Nadu 600096"""
        parts = [self.street_address or self.locality, self.area, self.city, self.state]
        address = ", ".join(parts)
        return f"{address} {self.postal_code}" if self.postal_code else address

    @property
    def _map_query(self) -> str:
        # The street address alone matches several "4th Cross" streets in Chennai;
        # with the clinic's name Google finds its own listing and exact pin.
        return quote_plus(f"{self.name}, {self.full_address}")

    @property
    def map_link(self) -> str | None:
        """Opens the location in Google Maps."""
        if self.maps_url:
            return self.maps_url
        if not self.street_address:
            return None
        return f"https://www.google.com/maps/search/?api=1&query={self._map_query}"

    @property
    def reviews_link(self) -> str | None:
        """Where "Read all reviews on Google" goes."""
        return self.google_reviews_url or self.map_link

    @property
    def directions_url(self) -> str | None:
        """Google Maps directions to the clinic from wherever the visitor is."""
        if not self.street_address:
            return self.maps_url
        return f"https://www.google.com/maps/dir/?api=1&destination={self._map_query}"

    @property
    def map_embed_url(self) -> str | None:
        """Embeddable Google map (loaded only when the visitor asks for it)."""
        if not self.street_address:
            return None
        return f"https://www.google.com/maps?q={self._map_query}&output=embed"

    @property
    def tel_href(self) -> str:
        return f"tel:{self.phone_e164}"

    def session(self, key: str) -> ConsultationSession | None:
        return next((s for s in self.sessions if s.key == key), None)

    @property
    def whatsapp_digits(self) -> str | None:
        """Number in the form wa.me links expect (country code, no '+')."""
        return self.whatsapp_e164.lstrip("+") if self.whatsapp_e164 else None

    @property
    def pending_items(self) -> list[str]:
        items = []
        if not self.street_address:
            items.append("Full street address and PIN code")
        if not self.consultation_days:
            items.append("Consultation days (and holiday closures)")
        if not self.email:
            items.append("Clinic email address")
        if not self.consultation_fee:
            items.append("Consultation fees")
        if not self.whatsapp_e164:
            items.append("WhatsApp number (if the clinic uses one)")
        elif not self.whatsapp_confirmed:
            items.append("Confirm the WhatsApp number used by the 'Send on WhatsApp' button")
        return items


@dataclass(frozen=True)
class Doctor:
    name: str
    qualifications: str
    title: str
    photo_alt: str
    registration_number: str | None = None
    registration_council: str | None = None
    registration_council_abbr: str | None = None
    languages: tuple[str, ...] = field(default_factory=tuple)
    # Other places the doctor currently consults, besides the clinic.
    hospitals: tuple[str, ...] = field(default_factory=tuple)
    # Hospitals named in the home page's doctor section (a subset of `hospitals`).
    home_hospitals: tuple[str, ...] = field(default_factory=tuple)
    # One line under the doctor's title (profile page and home page).
    headline: str | None = None
    years_experience: int | None = None
    # "About the Doctor" paragraphs, in the doctor's own words.
    bio: tuple[str, ...] = field(default_factory=tuple)
    # Home page: a two-line summary of the bio and short expertise tags.
    summary: str | None = None
    expertise: tuple[str, ...] = field(default_factory=tuple)

    @property
    def highest_qualification(self) -> str:
        """ "MS (Ortho)" from "MBBS, MS (Ortho)"."""
        return self.qualifications.split(", ")[-1]

    @property
    def registration(self) -> str | None:
        """Short form, e.g. "TNMC Reg. No. 109392"."""
        if not self.registration_number:
            return None
        prefix = f"{self.registration_council_abbr} " if self.registration_council_abbr else ""
        return f"{prefix}Reg. No. {self.registration_number}"

    @property
    def pending_items(self) -> list[str]:
        items = []
        if not self.registration_number:
            items.append("Medical council registration number")
        if not self.languages:
            items.append("Languages spoken")
        if not self.hospitals:
            items.append("Current hospital affiliations")
        if not self.bio:
            items.append("The doctor's profile (About the Doctor)")
        return items


CLINIC = Clinic(
    name="SMAHIE ORTHO CARE",
    tagline="Care That Keeps You Moving.",
    pillars=("Bone", "Spine", "Joint", "Movement"),
    locality="Thirumalai Nagar",
    area="Perungudi",
    city="Chennai",
    state="Tamil Nadu",
    country="India",
    country_code="IN",
    phone_e164="+919445489809",
    phone_display="+91 94454 89809",
    sessions=(
        ConsultationSession("morning", "Morning", time(10, 0), time(13, 0), "10:00 AM – 1:00 PM"),
        ConsultationSession("evening", "Evening", time(17, 0), time(20, 30), "05:00 PM – 8:30 PM"),
    ),
    # Assumed to be the appointment line; used by the "Send on WhatsApp" button.
    # TODO(clinic): confirm this number is on WhatsApp, then set whatsapp_confirmed=True.
    whatsapp_e164="+919445489809",
    street_address="4th Cross St, Phase-1, Thirumalai Nagar Annexe",
    postal_code="600096",
    weekly_closure="Sunday is a Holiday.",
    # TODO(clinic): email, consultation_days, consultation_fee
)

_APOLLO_OMR = "Apollo Speciality Hospital, OMR"
_APOLLO_MRC_NAGAR = "Apollo Spectra, MRC Nagar"
_APOLLO_VELACHERY = "Apollo Clinic, Velachery"

DOCTOR = Doctor(
    name="Dr. Arun Selvan R",
    qualifications="MBBS, MS (Ortho)",
    title="Consultant Orthopaedic Surgeon",
    photo_alt="Dr. Arun Selvan R, Consultant Orthopaedic Surgeon, in a navy blazer with arms folded",
    registration_number="109392",
    registration_council="Tamil Nadu Medical Council",
    registration_council_abbr="TNMC",
    languages=("Tamil", "English", "Malayalam"),
    hospitals=(_APOLLO_OMR, _APOLLO_MRC_NAGAR, _APOLLO_VELACHERY),
    home_hospitals=(_APOLLO_OMR, _APOLLO_MRC_NAGAR),
    headline="Expertise in Advanced Orthopaedic Care, Joint Replacement & Trauma Surgery",
    years_experience=10,
    bio=(
        "Dr. Arun Selvan R is an experienced Consultant Orthopaedic Surgeon with 10 years of professional "
        "experience in orthopaedic care. Currently practising at Apollo Speciality Hospital, OMR and MRC Nagar, "
        "Chennai, he specialises in complex trauma management, fracture fixation, hip and knee replacement "
        "surgeries, spine-related surgical management, and comprehensive musculoskeletal care.",
        "He is committed to providing evidence-based, personalised treatment focused on restoring mobility, "
        "improving function, and enhancing patients' quality of life.",
    ),
    summary=(
        "10 years of experience in complex trauma, fracture fixation, hip and knee replacement, and "
        f"spine-related surgical care. He sees patients at {CLINIC.name}, {CLINIC.area}."
    ),
    expertise=("Trauma & Fractures", "Hip & Knee Replacement", "Spine Care"),
)
