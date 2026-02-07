import configparser

def load_config(path="config.ini"):
    config = configparser.ConfigParser()
    if not config.read(path):
        raise FileNotFoundError(f"Config file not found: {path}")
    return config

def get_support_phone():
    config = load_config()
    return config.get('general', 'supportphone')

def get_support_email():
    config = load_config()
    return config.get('general', 'supportemail')

def get_admin_username():
    config = load_config()
    return config.get('admin', 'username')

def get_admin_password():
    config = load_config()
    return config.get('admin', 'password')

def is_referral_enabled():
    config = load_config()
    return config.getboolean('reffral', 'enabled')

def get_referral_bonus():
    config = load_config()
    return config.getint('reffral', 'Reffralbonus')

def get_referee_bonus():
    config = load_config()
    return config.getint('reffral', 'Reffeeebonus')

def is_offers_enabled():
    config = load_config()
    return config.getboolean('offers', 'enabled')

def get_offer_discount(code):
    config = load_config()
    if config.has_option('offers',code):
        return config.getint('offers', code)
    else:
        return 0

def is_zero_otp_enabled():
    config = load_config()
    return config.getboolean('otp', 'zero_otp')

def get_razorpay_id():
    config = load_config()
    return config.get('keys', 'razorpay_id')

def get_razorpay_secret():
    config = load_config()
    return config.get('keys', 'razorpay_secret')

def get_smtp_email():
    config = load_config()
    return config.get('email', 'SMTP_EMAIL')

def get_smtp_key():
    config = load_config()
    return config.get('email', 'SMTP_KEY')

def get_smtp_server():
    config = load_config()
    return config.get('email', 'SMTP_SERVER')

def get_smtp_port():
    config = load_config()
    return config.getint('email', 'SMTP_PORT')

def set_config_value(section, key, value, path="config.ini"):
    config = load_config(path)
    config.set(section, key, str(value))
    with open(path, 'w') as configfile:
        config.write(configfile)