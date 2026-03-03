import appModuleHandler
import controlTypes
import ui
import re
import api
from scriptHandler import script


class AppModule(appModuleHandler.AppModule):

    @script(
        description="Calculates total hours for matching category on the focused day only.",
        gesture="kb:NVDA+W",
    )
    def script_GetAllHoursPerCategory(self, gesture):
        obj = api.getFocusObject()

        if obj.role != controlTypes.ROLE_TABLECELL:
            ui.message("Geen afspraak geselecteerd.")
            return

        fullTitle = obj.name if obj.name else ""

        # 1. Parse the focused item
        category = self.GetCategoryFromTitle(fullTitle)
        dateStr = self.GetDateFromTitle(fullTitle)

        if not category or category == "No Subject":
            ui.message("Geen onderwerp gevonden.")
            return

        # 2. Inform the user what we are summing
        # Translates to: "Calculating Support for Tuesday March 3..."

        ui.message("============================================")
        ui.message(
            f"Totaal berekenen voor {category} op {dateStr if dateStr else 'deze dag'}..."
        )

        # 3. Aggregation
        totalMinutes = self.CalculateTotalCategoryMinutes(obj, category, dateStr)

        # 4. Report results
        hours = totalMinutes // 60
        minutes = totalMinutes % 60

        if totalMinutes == 0:
            ui.message(f"Geen andere afspraken gevonden voor {category}.")
        else:
            ui.message(f"Totaal: {hours} uur en {minutes} minuten.")
            ui.message("============================================")

    def event_gainFocus(self, obj, nextHandler):
        if obj.role == controlTypes.ROLE_TABLECELL:
            fullTitle = obj.name if obj.name else ""
            category = self.GetCategoryFromTitle(fullTitle)

            if category and category != "No Subject":
                duration = self.CalculateHoursPerAppointment(fullTitle)
                ui.message("============================================")
                ui.message(f"{category} ({duration})")
                ui.message("============================================")
        nextHandler()

    def GetCategoryFromTitle(self, text):
        if not text:
            return None
        parts = [p.strip() for p in text.split(",")]
        return parts[0] if parts[0] else "No Subject"

    def GetDateFromTitle(self, text):
        days = [
            "maandag",
            "dinsdag",
            "woensdag",
            "donderdag",
            "vrijdag",
            "zaterdag",
            "zondag",
        ]
        parts = [p.strip() for p in text.split(",")]

        for part in parts:
            if any(day in part.lower() for day in days):
                return part
        return ""

    def GetTimesFromText(self, text):
        return re.findall(r"\b\d{1,2}:\d{2}\b", text)

    def CalculateHoursPerAppointment(self, title):
        times = self.GetTimesFromText(title)
        if len(times) < 2:
            return "00:00"

        try:
            startH, startM = map(int, times[0].split(":"))
            endH, endM = map(int, times[1].split(":"))
            diff = (endH * 60 + endM) - (startH * 60 + startM)
            return f"{diff // 60:02}:{diff % 60:02}"
        except:
            return "00:00"

    def CalculateTotalCategoryMinutes(self, currentObj, targetCategory, targetDate):
        """
        Iterates through all items in the current view.
        Only adds time if BOTH the Category and the Date string match.
        """
        parent = currentObj.parent
        if not parent:
            return 0

        totalMinutes = 0
        seen_items = set()

        for child in parent.children:
            if child.role == controlTypes.ROLE_TABLECELL:
                childName = child.name if child.name else ""

                # Extract details for this specific child
                childCategory = self.GetCategoryFromTitle(childName)
                childDate = self.GetDateFromTitle(childName)

                if (
                    childCategory == targetCategory
                    and childDate == targetDate
                    and childCategory != "No Subject"
                ):

                    if childName in seen_items:
                        continue
                    seen_items.add(childName)

                    times = self.GetTimesFromText(childName)
                    if len(times) >= 2:
                        try:
                            startH, startM = map(int, times[0].split(":"))
                            endH, endM = map(int, times[1].split(":"))
                            totalMinutes += (endH * 60 + endM) - (startH * 60 + startM)
                        except:
                            continue
        return totalMinutes
