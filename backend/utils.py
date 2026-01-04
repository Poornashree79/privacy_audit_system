
def mask_name(name):
    if not name:
        return "***"
    
    if len(name) <= 2:
        return name[0] + "*"
    return name[0] + "*" * (len(name) - 2) + name[-1]


def mask_email(email):
    if not email or email == "N/A":
        return "***@***.***"
    
    if "@" not in email:
        return email

    username, domain = email.split("@")

    if len(username) <= 2:
        masked_username = username[0] + "*"
    else:
        masked_username = username[0] + "*" * (len(username) - 2) + username[-1]

    return masked_username + "@" + domain


def mask_phone(phone):
    if not phone or phone == "N/A" or phone == "None":
        return "***-***-****"
    
    phone = str(phone)
    if len(phone) < 4:
        return "*" * len(phone)
    return "*" * (len(phone) - 4) + phone[-4:]
