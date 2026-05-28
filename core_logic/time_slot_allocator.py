"""
core_logic/time_slot_allocator.py
──────────────────────────────────
Sliding Window time slot allocator for doctor scheduling.

Design:
  - Working hours: 09:00 – 18:00 with a 12:00–13:00 lunch break.
  - Each slot has a capacity of MAX_CAPACITY = 2 (two patients per slot).
  - find_free_slots() returns per-slot occupancy:
      booked_count   : 0, 1, or 2  (how many patients are in this slot)
      spots_left     : 2, 1, or 0
      occupied       : True only when booked_count >= MAX_CAPACITY
      is_critical_displaceable : True if a Critical patient could preempt
  - Slot duration is 30 minutes.

Clinic hours  : 09:00 – 18:00  (540 min working day)
Breaks        : 12:00 – 14:00  (no slots generated, lunch + handover)
Slot duration : 30 min → up to 16 slots per day
Capacity      : 2 patients per slot

Complexity:
  find_free_slots()  O(N)  where N = number of booked appointments
"""

from datetime import datetime
from typing import List, Tuple


# ── Clinic schedule constants (minutes from midnight) ──────────────────────
SLOT_MINUTES   = 30   # 30-minute appointment slots
MAX_CAPACITY   = 2    # maximum patients per slot


class TimeSlotAllocator:

    def find_free_slots(self, doctor_id: str, date_str: str,
                        duration_min: int = SLOT_MINUTES, priority_level: int = 3) -> List[dict]:
        """
        Find all 30-minute time slots for a doctor on a given date.

        Returns per-slot occupancy information so the UI can display:
          "2 left"  → booked_count = 0  (slot is empty)
          "1 left"  → booked_count = 1  (one patient already booked)
          greyed    → booked_count = 2  (slot is full, occupied = True)

        Permitted windows (30-min slots):
          - 10:00 AM – 12:00 PM  → 4 slots
          - 02:00 PM – 06:00 PM  → 8 slots
        Break window:
          - 12:00 PM – 02:00 PM  (no slots generated)

        Args:
            doctor_id:     e.g. 'DOC001'
            date_str:      'YYYY-MM-DD'
            duration_min:  slot length in minutes (clamped to 30 for this system)
            priority_level: 1 = Critical (can preempt), 2–5 = others

        Returns:
            list of dicts: {
                start, end, duration_min,
                booked_count, spots_left,
                occupied, is_critical_displaceable
            }
        """
        # Enforce 30-minute slots for the dual-patient system
        duration_min = SLOT_MINUTES

        # Allowed windows in minutes from midnight
        ALLOWED_WINDOWS = [
            (10 * 60, 12 * 60),   # 10:00 AM – 12:00 PM
            (14 * 60, 18 * 60),   # 02:00 PM – 06:00 PM
        ]

        # Load booked appointments for the doctor on this date from DB
        booked = self._load_schedule(doctor_id, date_str)

        slots: List[dict] = []
        for win_start, win_end in ALLOWED_WINDOWS:
            cursor = win_start
            while cursor + duration_min <= win_end:
                start_str = self._mins_to_hhmm(cursor)
                end_str   = self._mins_to_hhmm(cursor + duration_min)

                # Count how many confirmed bookings overlap this window
                booked_count      = 0
                has_displaceable  = False   # True if any booking has priority >= 3 (non-critical)
                for b_start, b_end, b_pri in booked:
                    if max(cursor, b_start) < min(cursor + duration_min, b_end):
                        booked_count += 1
                        if b_pri >= 3:
                            has_displaceable = True

                spots_left = max(0, MAX_CAPACITY - booked_count)

                # A slot is "occupied" (greyed) when both sub-slots are taken,
                # UNLESS the requester is Critical AND can displace a non-critical booking.
                is_critical_displaceable = (
                    priority_level == 1
                    and booked_count >= MAX_CAPACITY
                    and has_displaceable
                )
                occupied = (booked_count >= MAX_CAPACITY) and not is_critical_displaceable

                slots.append({
                    "start":                   start_str,
                    "end":                     end_str,
                    "duration_min":            duration_min,
                    "booked_count":            booked_count,
                    "spots_left":              spots_left,
                    "occupied":                occupied,
                    "is_critical_displaceable": is_critical_displaceable,
                })
                cursor += duration_min

        return slots

    def is_slot_available(self, doctor_id: str, datetime_str: str,
                          duration_min: int = SLOT_MINUTES, priority_level: int = 3) -> bool:
        """
        Validate whether the given datetime string falls in an allowed and
        non-occupied slot (spots_left > 0, or critical displaceable).
        """
        if not datetime_str:
            return False
        try:
            if "T" in datetime_str:
                dt = datetime.strptime(datetime_str[:19], "%Y-%m-%dT%H:%M:%S")
            else:
                dt = datetime.strptime(datetime_str[:19], "%Y-%m-%d %H:%M:%S")
        except Exception:
            return False

        date_str = dt.strftime("%Y-%m-%d")
        time_str = dt.strftime("%H:%M")

        slots = self.find_free_slots(doctor_id, date_str, SLOT_MINUTES, priority_level=priority_level)
        for slot in slots:
            if slot["start"] == time_str:
                return not slot["occupied"]

        return False

    # ── Private helpers ────────────────────────────────────────────────────

    def _load_schedule(self, doctor_id: str, date_str: str) -> List[Tuple[int, int, int]]:
        """
        Fetch booked appointments for a doctor on a date from DB.
        Returns list of (start_min, end_min, priority_level) tuples.
        Each appointment is assumed to occupy SLOT_MINUTES minutes.
        """
        from models.appointment import get_appointments_by_doctor_date
        rows = get_appointments_by_doctor_date(doctor_id, date_str)

        schedule = []
        for row in rows:
            dt_str = row["appointment_datetime"]
            try:
                dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                dt = datetime.strptime(dt_str[:19], "%Y-%m-%dT%H:%M:%S")

            start_min = dt.hour * 60 + dt.minute
            end_min   = start_min + SLOT_MINUTES
            pri = int(row.get("priority_level", 3))
            schedule.append((start_min, end_min, pri))

        return schedule

    @staticmethod
    def _mins_to_hhmm(minutes: int) -> str:
        """Convert minutes-from-midnight to 'HH:MM' string."""
        return f"{minutes // 60:02d}:{minutes % 60:02d}"
