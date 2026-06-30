from app.exceptions.not_found import ResourceNotFoundException


class ReportNotFoundException(ResourceNotFoundException):
    def __init__(self, report_name: str) -> None:
        super().__init__(
            message=f"Report '{report_name}' not found.",
            errors=[{"field": "report_name", "message": f"Unknown report: {report_name}"}],
        )
