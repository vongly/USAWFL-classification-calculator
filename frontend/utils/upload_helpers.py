
import pandas as pd

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class TournamentPlayerUpload(BaseModel):
    """Defines and validates an uploaded tournament player record."""

    model_config = ConfigDict(extra="allow")

    tournament_city: str
    tournament_year: int

    player_first_name: str
    player_last_name: str

    player_team_city: str
    player_team_name: str

    player_number: int = Field(ge=0, le=99)
    player_classification_value: int = Field(ge=1, le=5)

    @field_validator(
        "tournament_city",
        "player_first_name",
        "player_last_name",
        "player_team_city",
        "player_team_name",
    )
    @classmethod
    def validate_nonempty_strings(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be blank")

        return value


class AddUpdateTournamentPlayers:

    expected_columns = [
        "tournament_city",
        "tournament_year",
        "player_first_name",
        "player_last_name",
        "player_team_city",
        "player_team_name",
        "player_number",
        "player_classification_value",
    ]

    dtype_map = {
        "tournament_city": str,
        "tournament_year": int,
        "player_first_name": str,
        "player_last_name": str,
        "player_team_city": str,
        "player_team_name": str,
        "player_number": int,
        "player_classification_value": int,
    }

    dtype_expected = {
        "tournament_city": "object",
        "tournament_year": "int64",
        "player_first_name": "object",
        "player_last_name": "object",
        "player_team_city": "object",
        "player_team_name": "object",
        "player_number": "int64",
        "player_classification_value": "int64",
    }

    def __init__(self, df, tournaments, teams):

        self.df = df.copy()
        self.tournaments = tournaments
        self.teams = teams

        self.uploaded_columns = self.df.columns.to_list()

        self.tournament_city_year_combo = []
        self.tournament_city_year_existing = []

        self.team_city_name_combo = []
        self.team_city_name_existing = []

        self._build_lookup_columns()

    # -------------------------
    # Lookup columns
    # -------------------------

    def _build_lookup_columns(self):

        if {"tournament_city", "tournament_year"}.issubset(self.df.columns):

            self.df["tournament_city_year_combo"] = (
                self.df["tournament_city"].astype(str).str.strip().str.lower()
                + " "
                + self.df["tournament_year"].astype(str)
            )

            self.tournament_city_year_combo = (
                self.df["tournament_city_year_combo"].unique().tolist()
            )

        self.tournament_city_year_existing = [
            f'{t["city"].strip().lower()} {t["year"]}'
            for t in self.tournaments
        ]

        if {"player_team_city", "player_team_name"}.issubset(self.df.columns):

            self.df["team_city_name_combo"] = (
                self.df["player_team_city"].astype(str).str.strip().str.lower()
                + " "
                + self.df["player_team_name"].astype(str).str.strip().str.lower()
            )

            self.team_city_name_combo = (
                self.df["team_city_name_combo"].unique().tolist()
            )

        self.team_city_name_existing = [
            f'{team["city"].strip().lower()} {team["name"].strip().lower()}'
            for team in self.teams
        ]

    # -------------------------
    # Validation functions
    # -------------------------

    def check_expected_columns(self):

        missing_columns = [
            column
            for column in self.expected_columns
            if column not in self.uploaded_columns
        ]

        if missing_columns:
            return (
                "You are missing one or more of the expected column(s). "
                f'Expected columns are: {", ".join(self.expected_columns)}.'
            )

        return None

    def check_all_fields_correct_dtype(self):
        """
        Validate every uploaded row using Pydantic.

        Pydantic handles conversion of valid integer inputs,
        including integer values represented as strings.
        """

        if self.check_expected_columns():
            return self.check_expected_columns()

        try:
            validated_records = [
                TournamentPlayerUpload.model_validate(record)
                for record in self.df.to_dict(orient="records")
            ]

            self.df = pd.DataFrame([
                record.model_dump()
                for record in validated_records
            ])

            self.uploaded_columns = self.df.columns.to_list()
            self._build_lookup_columns()

        except ValidationError:
            return (
                "One or more fields are not in the correct format. "
                "Please make sure that all integer fields contain only integers."
            )

        return None

    def check_for_blank_cells(self):

        if self.check_expected_columns():
            return self.check_expected_columns()

        blank_field = (
            self.df[self.expected_columns].isna().any().any()
            or self.df[self.expected_columns]
            .select_dtypes(include=["object"])
            .apply(lambda column: column.astype(str).str.strip().eq(""))
            .any()
            .any()
        )

        if blank_field:
            return (
                "One or more cell(s) are empty. "
                "Make sure that there are no empty cells."
            )

        return None

    def check_if_tournaments_exists(self):

        tournaments_that_dont_exist = [
            tournament
            for tournament in self.tournament_city_year_combo
            if tournament not in self.tournament_city_year_existing
        ]

        if tournaments_that_dont_exist:
            return (
                "The following tournaments do not exist: "
                f'{", ".join(tournaments_that_dont_exist).title()}. '
                "Make sure that all uploaded tournament cities "
                "and corresponding years exist."
            )

        return None

    def check_if_teams_exists(self):

        teams_that_dont_exist = [
            team
            for team in self.team_city_name_combo
            if team not in self.team_city_name_existing
        ]

        if teams_that_dont_exist:
            return (
                "The following teams do not exist: "
                f'{", ".join(teams_that_dont_exist).title()}. '
                "Make sure that all uploaded team cities "
                "and corresponding teams exist."
            )

        return None

    def check_class_values_between_1_to_5(self):

        invalid_values = self.df[
            ~self.df["player_classification_value"].between(1, 5)
        ]

        if not invalid_values.empty:
            return (
                "All classification_values must be between 1-5, "
                "please enter proper classification values."
            )

        return None

    def check_player_num_between_0_99(self):

        invalid_values = self.df[
            ~self.df["player_number"].between(0, 99)
        ]

        if not invalid_values.empty:
            return (
                "All player_number values must be between 0-99, "
                "please enter proper player numbers."
            )

        return None

    # -------------------------
    # Map IDs
    # -------------------------

    def add_tournament_id_to_df(self):

        tournament_id_lookup = {
            f'{t["city"].strip().lower()} {t["year"]}': t["id"]
            for t in self.tournaments
        }

        self.df["tournament_id"] = (
            self.df["tournament_city_year_combo"]
            .map(tournament_id_lookup)
        )

    def add_team_id_to_df(self):

        team_id_lookup = {
            f'{team["city"].strip().lower()} {team["name"].strip().lower()}':
                team["id"]
            for team in self.teams
        }

        self.df["team_id"] = (
            self.df["team_city_name_combo"]
            .map(team_id_lookup)
        )

    def convert_dtype(self):

        self.df = self.df.astype(self.dtype_map)

    # -------------------------
    # Map slugs
    # -------------------------

    def create_tournament_slugs_list(self):

        tournament_slug_lookup = {
            f'{t["city"].strip().lower()} {t["year"]}': t["slug"]
            for t in self.tournaments
        }

        return (
            self.df["tournament_city_year_combo"]
            .map(tournament_slug_lookup)
            .to_list()
        )

    def create_team_slugs_list(self):

        team_slug_lookup = {
            f'{team["city"].strip().lower()} {team["name"].strip().lower()}':
                team["slug"]
            for team in self.teams
        }

        return (
            self.df["team_city_name_combo"]
            .map(team_slug_lookup)
            .to_list()
        )
