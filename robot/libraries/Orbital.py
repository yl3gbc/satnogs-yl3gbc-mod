from datetime import timezone

from robot.api.deco import keyword, library
from satnogs_predict import generate_fake_tle as satnogs_predict_generate_fake_tle


@library
class Orbital:

    @keyword
    def generate_fake_tle(self, latitude, longitude, date):
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        fake_tle = satnogs_predict_generate_fake_tle(
            latitude=float(latitude),
            longitude=float(longitude),
            date=date,
        )
        return fake_tle.to_list()
