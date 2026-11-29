from centralized.service import issue_security, get_security, transfer_security


class CentralizedAdapter:
    """Adapter exposing the centralized baseline through a common experiment interface."""

    name = "centralized"

    def issue(self, security_id, nominal_value, owner):
        issue_security(security_id, nominal_value, owner)
        return True

    def get(self, security_id):
        return get_security(security_id)

    def transfer(self, security_id, new_owner):
        transfer_security(security_id, new_owner)
        return True
