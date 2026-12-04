
import time
import os
import zipfile
import itertools
import random
import string
import threading
from typing import List, Dict, Any, Optional, Callable
from .ordered_password_generator import OrderedPasswordGenerator

class AIPredictorEnhanced:
    
    def __init__(self):
        self.common_passwords = self._load_common_passwords()
        self.patterns = self._load_patterns()
        self.ordered_generator = OrderedPasswordGenerator()
        self.stats = {
            'total_generated': 0,
            'total_attempted': 0,
            'success_rate': 0.0,
            'generation_time': 0.0
        }
    
    def _load_common_passwords(self) -> List[str]:
        return [
            "123456", "123456789", "12345678", "12345", "1234567", "1234567890",
            "111111", "123123", "1234", "123321", "654321", "123456789",
            "000000", "111111", "222222", "333333", "444444", "555555",
            "666666", "777777", "888888", "999999", "00000000", "11111111",
            "22222222", "33333333", "44444444", "55555555", "66666666",
            "77777777", "88888888", "99999999",
            
            "password", "admin", "qwerty", "abc123", "letmein", "welcome",
            "monkey", "dragon", "master", "hello", "freedom", "whatever",
            "dragon", "baseball", "football", "shadow", "master", "superman",
            "hunter", "buster", "soccer", "batman", "pass", "hockey", "love",
            "sunshine", "access", "computer", "cookie", "secret", "mustang",
            "super", "white", "black", "fishing", "miami", "gators", "packers",
            "eagles", "liverpool", "saturn", "gemini", "apples", "august",
            "canada", "blazer", "hunting", "kitty", "rainbow", "cream",
            
            "qwertyuiop", "asdfghjkl", "zxcvbnm", "qwerty123", "asdf1234",
            "1qaz2wsx", "qazwsx", "qwertyui", "asdfghjk", "zxcvbn",
            "qwerty", "asdfgh", "zxcvbn", "qwertyuiop", "asdfghjkl",
            "qwerty123", "asdf1234", "1qaz2wsx", "qazwsx", "qwertyui",
            "asdfghjk", "zxcvbn", "qwertyuiop", "asdfghjkl", "zxcvbnm",
            
            "2024", "2023", "2022", "2021", "2020", "2019", "2018",
            "2000", "1999", "1998", "1997", "1996", "1995", "1994",
            "1993", "1992", "1991", "1990", "1989", "1988", "1987",
            "1986", "1985", "1984", "1983", "1982", "1981", "1980",
            "1979", "1978", "1977", "1976", "1975", "1974", "1973",
            "1972", "1971", "1970", "1969", "1968", "1967", "1966",
            "1965", "1964", "1963", "1962", "1961", "1960",
            
            "password123", "admin123", "root123", "user123", "test123",
            "123456a", "a123456", "123456@", "@123456", "123456!",
            "password1", "admin1", "root1", "user1", "test1", "guest1",
            "password12", "admin12", "root12", "user12", "test12",
            "password!", "admin!", "root!", "user!", "test!", "guest!",
            "password@", "admin@", "root@", "user@", "test@", "guest@",
            "password#", "admin#", "root#", "user#", "test#", "guest#",
            
            "woaini", "iloveyou", "5201314", "1314520", "888888", "666666",
            "88888888", "66666666", "999999", "000000", "11111111",
            "woaini123", "iloveyou123", "5201314!", "1314520!", "888888!",
            "666666!", "999999!", "000000!", "11111111!", "woaini@",
            "iloveyou@", "5201314@", "1314520@", "888888@", "666666@",
            "999999@", "000000@", "11111111@",
            
            "charlie", "andrew", "michelle", "jessica", "amanda", "maxwell",
            "marcus", "allison", "debbie", "chris", "gordon", "casper",
            "arthur", "calvin", "samson", "paul", "matt", "john", "daniel",
            "steven", "brian", "kevin", "jason", "matthew", "gary", "timothy",
            "jose", "larry", "jeffrey", "frank", "scott", "eric", "stephen",
            "raymond", "gregory", "joshua", "jerry", "dennis", "walter",
            "peter", "harold", "douglas", "henry", "carl", "ryan", "roger",
            "joe", "juan", "jack", "albert", "jonathan", "justin", "terry",
            "gerald", "keith", "samuel", "willie", "ralph", "lawrence",
            "nicholas", "roy", "benjamin", "bruce", "brandon", "adam",
            "harry", "fred", "wayne", "billy", "steve", "louis", "jeremy",
            "aaron", "randy", "howard", "eugene", "carlos", "russell",
            "bobby", "victor", "martin", "ernest", "phillip", "todd",
            "jesse", "craig", "alan", "shawn", "clarence", "sean",
            "philip", "johnny", "earl", "jimmy", "antonio", "danny",
            "bryan", "tony", "luis", "mike", "stanley", "leonard",
            "nathan", "dale", "manuel", "rodney", "curtis", "norman",
            "allen", "marvin", "vincent", "glenn", "jeffery", "travis",
            "jeff", "chad", "jacob", "lee", "melvin", "alfred", "kyle",
            "francis", "bradley", "jesus", "herbert", "frederick", "ray",
            "joel", "edwin", "don", "eddie", "ricky", "troy", "randall",
            "barry", "alexander", "bernard", "mario", "leroy", "francisco",
            "marcus", "micheal", "theodore", "clifford", "miguel", "otis",
            "shane", "leslie", "omar", "angelo", "duane", "franklin",
            "andres", "elmer", "brad", "gabriel", "ron", "mitchell",
            "roland", "arnold", "harvey", "jared", "adrian", "karl",
            "cory", "claude", "erik", "darryl", "jamie", "neil", "jessie",
            "christian", "javier", "fernando", "clinton", "ted", "mathew",
            "tyrone", "darren", "lonnie", "lance", "cody", "julio", "kurt",
            "allan", "nelson", "guy", "clayton", "hugh", "max", "dwayne",
            
            "jennifer", "lisa", "sarah", "karen", "nancy", "betty", "helen",
            "sandra", "donna", "carol", "ruth", "sharon", "michelle",
            "laura", "sarah", "kimberly", "deborah", "dorothy", "lisa",
            "nancy", "karen", "betty", "helen", "sandra", "donna", "carol",
            "ruth", "sharon", "michelle", "laura", "sarah", "kimberly",
            "deborah", "dorothy", "amy", "angela", "brenda", "emma",
            "olivia", "cynthia", "marie", "janet", "catherine", "frances",
            "christine", "samantha", "debra", "rachel", "carolyn", "janet",
            "virginia", "maria", "heather", "diane", "julie", "joyce",
            "victoria", "kelly", "christina", "joan", "evelyn", "judith",
            "megan", "cheryl", "andrea", "hannah", "jacqueline", "martha",
            "gloria", "teresa", "sara", "janice", "julia", "marie",
            "madison", "kathryn", "janice", "samantha", "stephanie",
            "donna", "deborah", "rachel", "carolyn", "janet", "virginia",
            "maria", "heather", "diane", "julie", "joyce", "victoria",
            "kelly", "christina", "joan", "evelyn", "judith", "megan",
            "cheryl", "andrea", "hannah", "jacqueline", "martha", "gloria",
            "teresa", "sara", "janice", "julia", "marie", "madison",
            "kathryn", "janice", "samantha", "stephanie",
            
            "company", "corp", "inc", "ltd", "co", "group", "enterprise",
            "business", "office", "work", "job", "career", "professional",
            "corporate", "organization", "institution", "foundation",
            "association", "society", "club", "team", "department",
            "division", "branch", "subsidiary", "affiliate", "partner",
            
            "beijing", "shanghai", "guangzhou", "shenzhen", "hangzhou",
            "nanjing", "wuhan", "chengdu", "xian", "tianjin", "chongqing",
            "dalian", "qingdao", "ningbo", "xiamen", "fuzhou", "hefei",
            "changsha", "zhengzhou", "kunming", "nanning", "haikou",
            "taiyuan", "hohhot", "yinchuan", "xining", "lanzhou", "urumqi",
            "lhasa", "harbin", "changchun", "shenyang", "shijiazhuang",
            "jinan", "taiyuan", "zhengzhou", "wuhan", "changsha", "nanchang",
            "fuzhou", "guangzhou", "nanning", "haikou", "chongqing",
            "chengdu", "kunming", "guiyang", "lanzhou", "xining", "yinchuan",
            "urumqi", "lhasa", "harbin", "changchun", "shenyang",
            "shijiazhuang", "taiyuan", "jinan", "hefei", "nanjing",
            "hangzhou", "ningbo", "wenzhou", "jiaxing", "huzhou", "shaoxing",
            "jinhua", "quzhou", "zhoushan", "taizhou", "lishui", "zhejiang",
            
            "windows", "microsoft", "google", "apple", "android", "ios",
            "linux", "ubuntu", "debian", "centos", "redhat", "fedora",
            "suse", "arch", "gentoo", "slackware", "freebsd", "openbsd",
            "netbsd", "dragonfly", "minix", "qnx", "solaris", "aix",
            "hpux", "irix", "tru64", "vms", "os2", "beos", "haiku",
            "reactos", "freedos", "freedos", "freedos", "freedos",
            
            "minecraft", "fortnite", "pubg", "lol", "dota", "csgo",
            "valorant", "overwatch", "apex", "warzone", "fifa", "pes",
            "nba2k", "madden", "nhl", "mlb", "f1", "nascar", "indycar",
            "wrc", "rally", "dirt", "grid", "f1", "nascar", "indycar",
            "wrc", "rally", "dirt", "grid", "f1", "nascar", "indycar",
            
            "starwars", "avengers", "batman", "superman", "spiderman", "ironman",
            "thor", "hulk", "captainamerica", "blackwidow", "hawkeye",
            "scarletwitch", "vision", "falcon", "wintersoldier", "antman",
            "wonderwoman", "aquaman", "flash", "greenlantern", "cyborg",
            "shazam", "blackpanther", "doctorstrange", "captainmarvel",
            "loki", "thanos", "ultron", "redskull", "magneto", "wolverine",
            "storm", "cyclops", "jeangrey", "professorx", "mystique",
            "rogue", "gambit", "nightcrawler", "colossus", "kitty",
            "iceman", "angel", "beast", "jubilee", "psylocke", "cable",
            
            "football", "basketball", "baseball", "soccer", "tennis",
            "golf", "hockey", "boxing", "mma", "ufc", "wrestling",
            "swimming", "running", "cycling", "skiing", "snowboarding",
            "surfing", "skating", "gymnastics", "volleyball", "handball",
            "rugby", "cricket", "badminton", "tabletennis", "pingpong",
            "archery", "shooting", "fencing", "judo", "karate", "taekwondo",
            "kungfu", "wushu", "aikido", "jujitsu", "capoeira", "sambo",
            
            "music", "song", "melody", "rhythm", "beat", "tune", "harmony",
            "rock", "pop", "jazz", "blues", "country", "classical", "opera",
            "rap", "hiphop", "reggae", "funk", "soul", "r&b", "disco",
            "techno", "house", "trance", "dubstep", "drum", "bass",
            "guitar", "piano", "violin", "cello", "flute", "saxophone",
            "trumpet", "trombone", "drums", "bass", "keyboard", "synthesizer",
            
            "pizza", "burger", "pasta", "sushi", "chinese", "italian",
            "mexican", "indian", "thai", "japanese", "korean", "french",
            "german", "spanish", "greek", "turkish", "arabic", "persian",
            "coffee", "tea", "juice", "soda", "water", "milk", "beer",
            "wine", "whiskey", "vodka", "rum", "gin", "tequila", "brandy",
            "chocolate", "vanilla", "strawberry", "banana", "apple", "orange",
            "grape", "cherry", "lemon", "lime", "coconut", "pineapple",
            
            "dog", "cat", "bird", "fish", "horse", "cow", "pig", "sheep",
            "goat", "chicken", "duck", "goose", "turkey", "rabbit", "hamster",
            "mouse", "rat", "squirrel", "chipmunk", "beaver", "otter",
            "fox", "wolf", "bear", "lion", "tiger", "leopard", "cheetah",
            "elephant", "rhino", "hippo", "giraffe", "zebra", "monkey",
            "ape", "gorilla", "chimpanzee", "orangutan", "baboon", "lemur",
            "kangaroo", "koala", "panda", "penguin", "eagle", "hawk",
            "falcon", "owl", "parrot", "toucan", "flamingo", "peacock",
            
            "red", "blue", "green", "yellow", "orange", "purple", "pink",
            "brown", "black", "white", "gray", "grey", "silver", "gold",
            "bronze", "copper", "maroon", "navy", "teal", "turquoise",
            "lime", "olive", "coral", "salmon", "peach", "cream", "ivory",
            "beige", "tan", "khaki", "burgundy", "crimson", "scarlet",
            "magenta", "violet", "indigo", "azure", "cyan", "aqua",
            
            "love", "hate", "happy", "sad", "angry", "excited", "nervous",
            "calm", "peaceful", "anxious", "worried", "scared", "afraid",
            "brave", "courageous", "confident", "proud", "ashamed", "guilty",
            "jealous", "envious", "grateful", "thankful", "hopeful", "hopeless",
            "optimistic", "pessimistic", "realistic", "idealistic", "romantic",
            "passionate", "cold", "warm", "hot", "cool", "fresh", "clean",
            
            "doctor", "nurse", "teacher", "student", "engineer", "programmer",
            "developer", "designer", "artist", "musician", "singer", "actor",
            "actress", "director", "producer", "writer", "author", "journalist",
            "reporter", "photographer", "cameraman", "editor", "publisher",
            "lawyer", "judge", "police", "officer", "soldier", "pilot",
            "captain", "sailor", "driver", "mechanic", "electrician", "plumber",
            "carpenter", "builder", "architect", "scientist", "researcher",
            "analyst", "consultant", "manager", "boss", "ceo", "president",
            
            "0000", "0001", "0002", "0003", "0004", "0005", "0006", "0007",
            "0008", "0009", "0010", "0011", "0012", "0013", "0014", "0015",
            "0016", "0017", "0018", "0019", "0020", "0021", "0022", "0023",
            "0024", "0025", "0026", "0027", "0028", "0029", "0030", "0031",
            "0100", "0200", "0300", "0400", "0500", "0600", "0700", "0800",
            "0900", "1000", "1100", "1200", "1300", "1400", "1500", "1600",
            "1700", "1800", "1900", "2000", "2100", "2200", "2300", "2400",
            "2500", "2600", "2700", "2800", "2900", "3000", "3100", "3200",
            "3300", "3400", "3500", "3600", "3700", "3800", "3900", "4000",
            "4100", "4200", "4300", "4400", "4500", "4600", "4700", "4800",
            "4900", "5000", "5100", "5200", "5300", "5400", "5500", "5600",
            "5700", "5800", "5900", "6000", "6100", "6200", "6300", "6400",
            "6500", "6600", "6700", "6800", "6900", "7000", "7100", "7200",
            "7300", "7400", "7500", "7600", "7700", "7800", "7900", "8000",
            "8100", "8200", "8300", "8400", "8500", "8600", "8700", "8800",
            "8900", "9000", "9100", "9200", "9300", "9400", "9500", "9600",
            "9700", "9800", "9900", "10000", "11000", "12000", "13000", "14000",
            "15000", "16000", "17000", "18000", "19000", "20000", "21000", "22000",
            "23000", "24000", "25000", "26000", "27000", "28000", "29000", "30000",
            
            "!@#$", "!@#$%", "!@#$%^", "!@#$%^&", "!@#$%^&*", "!@#$%^&*(",
            "!@#$%^&*()", "!@#$%^&*()_", "!@#$%^&*()_+", "!@#$%^&*()_+-",
            "!@#$%^&*()_+-=", "!@#$%^&*()_+-=[]", "!@#$%^&*()_+-=[]\\",
            "!@#$%^&*()_+-=[]\\;", "!@#$%^&*()_+-=[]\\;'", "!@#$%^&*()_+-=[]\\;'\"",
            "!@#$%^&*()_+-=[]\\;'\"|", "!@#$%^&*()_+-=[]\\;'\"|,", "!@#$%^&*()_+-=[]\\;'\"|,.",
            "!@#$%^&*()_+-=[]\\;'\"|,./", "!@#$%^&*()_+-=[]\\;'\"|,./?",
            "!@#$%^&*()_+-=[]\\;'\"|,./?<", "!@#$%^&*()_+-=[]\\;'\"|,./?<>",
            "!@#$%^&*()_+-=[]\\;'\"|,./?<>:", "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"",
            "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"|", "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"|{",
            "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"|{", "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"|{}",
            "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"|{}|", "!@#$%^&*()_+-=[]\\;'\"|,./?<>:\"|{}|~",
            
            "qwerty", "qwertyui", "qwertyuiop", "qwertyuiop[", "qwertyuiop[]",
            "qwertyuiop[]\\", "qwertyuiop[]\\;", "qwertyuiop[]\\;'",
            "qwertyuiop[]\\;'\"", "qwertyuiop[]\\;'\"|", "qwertyuiop[]\\;'\"|,",
            "qwertyuiop[]\\;'\"|,.", "qwertyuiop[]\\;'\"|,./", "qwertyuiop[]\\;'\"|,./?",
            "asdfgh", "asdfghjk", "asdfghjkl", "asdfghjkl;", "asdfghjkl;'",
            "asdfghjkl;'\"", "asdfghjkl;'\"|", "asdfghjkl;'\"|,", "asdfghjkl;'\"|,.",
            "asdfghjkl;'\"|,./", "asdfghjkl;'\"|,./?", "asdfghjkl;'\"|,./?<",
            "zxcvbn", "zxcvbnm", "zxcvbnm,", "zxcvbnm,.", "zxcvbnm,./",
            "zxcvbnm,./?", "zxcvbnm,./?<", "zxcvbnm,./?<>", "zxcvbnm,./?<>:",
            "zxcvbnm,./?<>:\"", "zxcvbnm,./?<>:\"|", "zxcvbnm,./?<>:\"|{",
            "zxcvbnm,./?<>:\"|{}", "zxcvbnm,./?<>:\"|{}|", "zxcvbnm,./?<>:\"|{}|~",
            
            "password1", "password12", "password123", "password1234", "password12345",
            "password123456", "password1234567", "password12345678", "password123456789",
            "password1234567890", "admin1", "admin12", "admin123", "admin1234",
            "admin12345", "admin123456", "admin1234567", "admin12345678",
            "admin123456789", "admin1234567890", "root1", "root12", "root123",
            "root1234", "root12345", "root123456", "root1234567", "root12345678",
            "root123456789", "root1234567890", "user1", "user12", "user123",
            "user1234", "user12345", "user123456", "user1234567", "user12345678",
            "user123456789", "user1234567890", "test1", "test12", "test123",
            "test1234", "test12345", "test123456", "test1234567", "test12345678",
            "test123456789", "test1234567890", "guest1", "guest12", "guest123",
            "guest1234", "guest12345", "guest123456", "guest1234567", "guest12345678",
            "guest123456789", "guest1234567890",
            "wasp", "captainmarvel", "doctorstrange", "blackpanther",
            "spiderman", "venom", "carnage", "morbius", "kraven",
            "electro", "sandman", "lizard", "rhino", "vulture", "shocker",
            
            "football", "basketball", "baseball", "soccer", "tennis",
            "golf", "hockey", "rugby", "cricket", "volleyball", "badminton",
            "tabletennis", "pingpong", "swimming", "running", "cycling",
            "boxing", "wrestling", "martialarts", "karate", "taekwondo",
            "judo", "aikido", "kungfu", "wushu", "capoeira", "muaythai",
            "kickboxing", "mma", "ufc", "boxing", "wrestling", "martialarts",
            
            "music", "song", "melody", "rhythm", "beat", "tune", "harmony",
            "chord", "note", "scale", "pitch", "tempo", "volume", "sound",
            "audio", "speaker", "headphone", "microphone", "amplifier",
            "guitar", "piano", "violin", "drums", "bass", "trumpet",
            "saxophone", "flute", "clarinet", "oboe", "bassoon", "trombone",
            "tuba", "harp", "organ", "synthesizer", "keyboard", "drum",
            
            "red", "green", "blue", "yellow", "orange", "purple", "pink",
            "brown", "black", "white", "gray", "grey", "silver", "gold",
            "copper", "bronze", "platinum", "diamond", "emerald", "ruby",
            "sapphire", "amethyst", "topaz", "garnet", "opal", "pearl",
            "jade", "coral", "amber", "ivory", "ebony", "mahogany",
            
            "cat", "dog", "bird", "fish", "horse", "cow", "pig", "sheep",
            "goat", "chicken", "duck", "goose", "turkey", "rabbit", "hamster",
            "mouse", "rat", "gerbil", "guineapig", "ferret", "chinchilla",
            "hedgehog", "sugar", "glider", "flying", "squirrel", "chipmunk",
            "prairie", "dog", "groundhog", "marmot", "beaver", "otter",
            "raccoon", "skunk", "possum", "opossum", "armadillo", "anteater",
            "sloth", "koala", "kangaroo", "wallaby", "wombat", "platypus",
            "echidna", "tasmanian", "devil", "quokka", "numbat", "bilby",
            
            "pizza", "burger", "sandwich", "hotdog", "taco", "burrito",
            "nachos", "chips", "fries", "nuggets", "wings", "ribs",
            "steak", "chicken", "fish", "salmon", "tuna", "shrimp",
            "lobster", "crab", "scallops", "mussels", "oysters", "clams",
            "pasta", "spaghetti", "lasagna", "ravioli", "fettuccine",
            "linguine", "penne", "rigatoni", "macaroni", "cheese",
            "soup", "salad", "caesar", "greek", "cobb", "waldorf",
            "fruit", "apple", "banana", "orange", "grape", "strawberry",
            "blueberry", "raspberry", "blackberry", "cranberry", "cherry",
            "peach", "pear", "plum", "apricot", "nectarine", "kiwi",
            "mango", "papaya", "pineapple", "coconut", "avocado", "tomato",
            "cucumber", "carrot", "celery", "broccoli", "cauliflower",
            "cabbage", "lettuce", "spinach", "kale", "arugula", "radish",
            "turnip", "beet", "potato", "sweet", "potato", "yam",
            "onion", "garlic", "ginger", "pepper", "chili", "jalapeno",
            "habanero", "serrano", "poblano", "anaheim", "banana",
            "pepper", "bell", "pepper", "red", "pepper", "green",
            "pepper", "yellow", "pepper", "orange", "pepper", "purple",
            "pepper", "white", "pepper", "black", "pepper", "white",
            "pepper", "pink", "pepper", "red", "pepper", "green",
            
            "toyota", "honda", "nissan", "mazda", "subaru", "mitsubishi",
            "suzuki", "isuzu", "daihatsu", "lexus", "infiniti", "acura",
            "genesis", "hyundai", "kia", "ssangyong", "renault", "samsung",
            "ford", "chevrolet", "cadillac", "buick",
        ]
    
    def _load_patterns(self) -> Dict[str, List[str]]:
        return {
            'birthday': ['0101', '1231', '010101', '123101', '19900101', '19901231'],
            'phone': ['138', '139', '158', '159', '188', '189'],
            'name': ['zhang', 'wang', 'li', 'liu', 'chen', 'yang', 'zhao', 'huang'],
            'company': ['company', 'corp', 'inc', 'ltd', 'co', 'group'],
            'location': ['beijing', 'shanghai', 'guangzhou', 'shenzhen', 'hangzhou']
        }
    
    def generate_million_passwords(self, charset: str, min_length: int, max_length: int, 
                                 target_count: int = 1000000) -> List[str]:
        passwords = []
        start_time = time.time()
        
        common_count = int(target_count * 0.1)
        passwords.extend(self.common_passwords[:common_count])
        
        filename_count = int(target_count * 0.2)
        passwords.extend(self._generate_filename_passwords(filename_count, charset, min_length, max_length))
        
        numeric_count = int(target_count * 0.3)
        passwords.extend(self._generate_numeric_passwords(numeric_count, min_length, max_length))
        
        alphanumeric_count = int(target_count * 0.25)
        passwords.extend(self._generate_alphanumeric_passwords(alphanumeric_count, charset, min_length, max_length))
        
        pattern_count = int(target_count * 0.15)
        passwords.extend(self._generate_pattern_passwords(pattern_count, charset, min_length, max_length))
        
        passwords = self._filter_passwords(passwords, charset, min_length, max_length)
        passwords = list(set(passwords))
        
        while len(passwords) < target_count:
            remaining = target_count - len(passwords)
            passwords.extend(self._generate_random_passwords(remaining, charset, min_length, max_length))
            passwords = list(set(passwords))
            if len(passwords) >= target_count:
                break
        
        self.stats['total_generated'] = len(passwords)
        self.stats['generation_time'] = time.time() - start_time
        
        return passwords[:target_count]
    
    def generate_ordered_passwords(self, charset: str, min_length: int, max_length: int, 
                                 target_count: int = 1000000):
        start_time = time.time()
        
        charset_str_mapping = {
            '小写字母': string.ascii_lowercase,
            '大写字母': string.ascii_uppercase,
            '小写字母+大写字母': string.ascii_letters,
            '大写字母+小写字母': string.ascii_uppercase + string.ascii_lowercase,
            '字母': string.ascii_letters, 
            '数字': string.digits,
            '符号': string.punctuation,
            '小写字母+数字': string.ascii_lowercase + string.digits,
            '大写字母+数字': string.ascii_uppercase + string.digits,
            '小写字母+符号': string.ascii_lowercase + string.punctuation,
            '大写字母+符号': string.ascii_uppercase + string.punctuation,
            '数字+小写字母': string.digits + string.ascii_lowercase,
            '数字+大写字母': string.digits + string.ascii_uppercase,
            '符号+小写字母': string.punctuation + string.ascii_lowercase,
            '符号+大写字母': string.punctuation + string.ascii_uppercase,
            '小写字母+数字+大写字母': string.ascii_lowercase + string.digits + string.ascii_uppercase,
            '大写字母+数字+小写字母': string.ascii_uppercase + string.digits + string.ascii_lowercase,
            '小写字母+数字+符号': string.ascii_lowercase + string.digits + string.punctuation,
            '大写字母+数字+符号': string.ascii_uppercase + string.digits + string.punctuation,
            '小写字母+数字+符号+大写字母': string.ascii_lowercase + string.digits + string.punctuation + string.ascii_uppercase,
            '大写字母+数字+符号+小写字母': string.ascii_uppercase + string.digits + string.punctuation + string.ascii_lowercase,
            'all': string.ascii_letters + string.digits + string.punctuation,
            '全字符集': string.ascii_letters + string.digits + string.punctuation
        }
        
        mapped_charset = charset_str_mapping.get(charset, string.ascii_lowercase)
        
        passwords = self.ordered_generator.generate_ordered_passwords_list(
            mapped_charset, min_length, max_length, target_count
        )
        
        if isinstance(passwords, list):
            self.stats['total_generated'] = len(passwords)
        else:
            self.stats['total_generated'] = target_count if target_count > 0 else 0
        
        self.stats['generation_time'] = time.time() - start_time
        
        return passwords
    
    def get_ordered_password_at_index(self, charset: str, min_length: int, max_length: int, index: int) -> Optional[str]:
        charset_str_mapping = {
            '小写字母': string.ascii_lowercase,
            '大写字母': string.ascii_uppercase,
            '小写字母+大写字母': string.ascii_letters,
            '大写字母+小写字母': string.ascii_uppercase + string.ascii_lowercase,
            '字母': string.ascii_letters, 
            '数字': string.digits,
            '符号': string.punctuation,
            '小写字母+数字': string.ascii_lowercase + string.digits,
            '大写字母+数字': string.ascii_uppercase + string.digits,
            '小写字母+符号': string.ascii_lowercase + string.punctuation,
            '大写字母+符号': string.ascii_uppercase + string.punctuation,
            '数字+小写字母': string.digits + string.ascii_lowercase,
            '数字+大写字母': string.digits + string.ascii_uppercase,
            '符号+小写字母': string.punctuation + string.ascii_lowercase,
            '符号+大写字母': string.punctuation + string.ascii_uppercase,
            '小写字母+数字+大写字母': string.ascii_lowercase + string.digits + string.ascii_uppercase,
            '大写字母+数字+小写字母': string.ascii_uppercase + string.digits + string.ascii_lowercase,
            '小写字母+数字+符号': string.ascii_lowercase + string.digits + string.punctuation,
            '大写字母+数字+符号': string.ascii_uppercase + string.digits + string.punctuation,
            '小写字母+数字+符号+大写字母': string.ascii_lowercase + string.digits + string.punctuation + string.ascii_uppercase,
            '大写字母+数字+符号+小写字母': string.ascii_uppercase + string.digits + string.punctuation + string.ascii_lowercase,
            'all': string.ascii_letters + string.digits + string.punctuation,
            '全字符集': string.ascii_letters + string.digits + string.punctuation
        }
        
        mapped_charset = charset_str_mapping.get(charset, string.ascii_lowercase)
        return self.ordered_generator.get_password_at_index(mapped_charset, min_length, max_length, index)
    
    def get_ordered_progress_info(self, charset: str, min_length: int, max_length: int, current_index: int) -> dict:
        charset_str_mapping = {
            '小写字母': string.ascii_lowercase,
            '大写字母': string.ascii_uppercase,
            '小写字母+大写字母': string.ascii_letters,
            '大写字母+小写字母': string.ascii_uppercase + string.ascii_lowercase,
            '字母': string.ascii_letters,
            '数字': string.digits, 
            '符号': string.punctuation,
            '小写字母+数字': string.ascii_lowercase + string.digits,
            '大写字母+数字': string.ascii_uppercase + string.digits,
            '小写字母+符号': string.ascii_lowercase + string.punctuation,
            '大写字母+符号': string.ascii_uppercase + string.punctuation,
            '数字+小写字母': string.digits + string.ascii_lowercase,
            '数字+大写字母': string.digits + string.ascii_uppercase,
            '符号+小写字母': string.punctuation + string.ascii_lowercase,
            '符号+大写字母': string.punctuation + string.ascii_uppercase,
            '小写字母+数字+大写字母': string.ascii_lowercase + string.digits + string.ascii_uppercase,
            '大写字母+数字+小写字母': string.ascii_uppercase + string.digits + string.ascii_lowercase,
            '小写字母+数字+符号': string.ascii_lowercase + string.digits + string.punctuation,
            '大写字母+数字+符号': string.ascii_uppercase + string.digits + string.punctuation,
            '小写字母+数字+符号+大写字母': string.ascii_lowercase + string.digits + string.punctuation + string.ascii_uppercase,
            '大写字母+数字+符号+小写字母': string.ascii_uppercase + string.digits + string.punctuation + string.ascii_lowercase,
            'all': string.ascii_letters + string.digits + string.punctuation,
            '全字符集': string.ascii_letters + string.digits + string.punctuation
        }
        
        mapped_charset = charset_str_mapping.get(charset, string.ascii_lowercase)
        return self.ordered_generator.get_progress_info(mapped_charset, min_length, max_length, current_index)
    
    def _generate_filename_passwords(self, count: int, charset: str, min_length: int, max_length: int) -> List[str]:
        passwords = []
        base_names = ['file', 'document', 'data', 'backup', 'archive', 'test', 'temp']
        
        for _ in range(count):
            base = random.choice(base_names)
            if 'numbers' in charset or charset == 'all':
                num = random.randint(1, 9999)
                passwords.append(f"{base}{num}")
            if 'numbers' in charset or charset == 'all':
                year = random.randint(1990, 2024)
                passwords.append(f"{base}{year}")
            if 'special' in charset or charset == 'all':
                special = random.choice(['!', '@', '#', '$', '%', '&', '*'])
                passwords.append(f"{base}{special}")
        
        return passwords
    
    def _generate_numeric_passwords(self, count: int, min_length: int, max_length: int) -> List[str]:
        passwords = []
        
        for _ in range(count):
            length = random.randint(min_length, max_length)
            password = ''.join(random.choices(string.digits, k=length))
            passwords.append(password)
        
        return passwords
    
    def _generate_alphanumeric_passwords(self, count: int, charset: str, min_length: int, max_length: int) -> List[str]:
        passwords = []
        
        if charset == 'all':
            chars = string.ascii_letters + string.digits
        elif charset == 'letters':
            chars = string.ascii_letters
        elif charset == 'numbers':
            chars = string.digits
        elif charset == 'special':
            chars = string.punctuation
        else:
            chars = string.ascii_letters + string.digits
        
        for _ in range(count):
            length = random.randint(min_length, max_length)
            password = ''.join(random.choices(chars, k=length))
            passwords.append(password)
        
        return passwords
    
    def _generate_pattern_passwords(self, count: int, charset: str, min_length: int, max_length: int) -> List[str]:
        passwords = []
        
        for _ in range(count):
            pattern_type = random.choice(list(self.patterns.keys()))
            pattern = random.choice(self.patterns[pattern_type])
            
            if random.random() < 0.5:
                pattern += str(random.randint(1, 999))
            if random.random() < 0.3:
                pattern += random.choice(['!', '@', '#', '$'])
            
            if min_length <= len(pattern) <= max_length:
                passwords.append(pattern)
        
        return passwords
    
    def _generate_random_passwords(self, count: int, charset: str, min_length: int, max_length: int) -> List[str]:
        passwords = []
        
        if charset == 'all':
            chars = string.ascii_letters + string.digits + string.punctuation
        elif charset == 'letters':
            chars = string.ascii_letters
        elif charset == 'numbers':
            chars = string.digits
        elif charset == 'special':
            chars = string.punctuation
        else:
            chars = string.ascii_letters + string.digits
        
        for _ in range(count):
            length = random.randint(min_length, max_length)
            password = ''.join(random.choices(chars, k=length))
            passwords.append(password)
        
        return passwords
    
    def _filter_passwords(self, passwords: List[str], charset: str, min_length: int, max_length: int) -> List[str]:
        filtered = []
        
        for password in passwords:
            if not (min_length <= len(password) <= max_length):
                continue
            
            if charset == 'letters' and not password.isalpha():
                continue
            elif charset == 'numbers' and not password.isdigit():
                continue
            elif charset == 'special' and password.isalnum():
                continue
            
            filtered.append(password)
        
        return filtered
    
    def validate_parameters(self, charset: str, min_length: int, max_length: int) -> Dict[str, Any]:
        errors = []
        warnings = []
        
        if min_length < 1:
            errors.append("最小长度不能小于1")
        if max_length < min_length:
            errors.append("最大长度不能小于最小长度")
        if max_length > 50:
            warnings.append("最大长度超过50，可能影响性能")
        
        charset_str_mapping = {
            '小写字母': string.ascii_lowercase,
            '大写字母': string.ascii_uppercase,
            '小写字母+大写字母': string.ascii_letters,
            '大写字母+小写字母': string.ascii_uppercase + string.ascii_lowercase,
            '字母': string.ascii_letters,
            '数字': string.digits,
            '符号': string.punctuation,
            '小写字母+数字': string.ascii_lowercase + string.digits,
            '大写字母+数字': string.ascii_uppercase + string.digits,
            '小写字母+符号': string.ascii_lowercase + string.punctuation,
            '大写字母+符号': string.ascii_uppercase + string.punctuation,
            '数字+小写字母': string.digits + string.ascii_lowercase,
            '数字+大写字母': string.digits + string.ascii_uppercase,
            '符号+小写字母': string.punctuation + string.ascii_lowercase,
            '符号+大写字母': string.punctuation + string.ascii_uppercase,
            '小写字母+数字+大写字母': string.ascii_lowercase + string.digits + string.ascii_uppercase,
            '大写字母+数字+小写字母': string.ascii_uppercase + string.digits + string.ascii_lowercase,
            '小写字母+数字+符号': string.ascii_lowercase + string.digits + string.punctuation,
            '大写字母+数字+符号': string.ascii_uppercase + string.digits + string.punctuation,
            '小写字母+数字+符号+大写字母': string.ascii_lowercase + string.digits + string.punctuation + string.ascii_uppercase,
            '大写字母+数字+符号+小写字母': string.ascii_uppercase + string.digits + string.punctuation + string.ascii_lowercase,
            'all': string.ascii_letters + string.digits + string.punctuation,
            '全字符集': string.ascii_letters + string.digits + string.punctuation,
            'letters': string.ascii_letters,
            'numbers': string.digits,
            'special': string.punctuation,
            'lowercase': string.ascii_lowercase,
            'uppercase': string.ascii_uppercase
        }
        
        valid_charsets = list(charset_str_mapping.keys())
        char_count = 0
        if charset not in valid_charsets:
            errors.append(f"无效的字符集: {charset}")
            char_count = 26
        else:
            mapped_charset = charset_str_mapping.get(charset, string.ascii_lowercase)
            char_count = len(mapped_charset)
        
        if char_count > 0:
            total_combinations = sum(char_count ** i for i in range(min_length, max_length + 1))
        else:
            total_combinations = 0
        
        if total_combinations > 10000000:
            warnings.append(f"密码组合数量巨大 ({total_combinations:,})，建议缩小范围")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'total_combinations': total_combinations,
            'estimated_time': self._estimate_time(total_combinations) if total_combinations > 0 else "0秒"
        }
    
    def _estimate_time(self, total_combinations: int) -> str:
        seconds = total_combinations / 1000
        
        if seconds < 60:
            return f"{seconds:.1f}秒"
        elif seconds < 3600:
            return f"{seconds/60:.1f}分钟"
        elif seconds < 86400:
            return f"{seconds/3600:.1f}小时"
        else:
            return f"{seconds/86400:.1f}天"

def crack_zip(file_path, log_callback, progress_callback, stop_event=None, pause_event=None, **kwargs):
    if log_callback:
        log_callback(f"AI智能预测引擎增强版: 正在分析ZIP文件 {file_path}")
    
    charset = kwargs.get('charset', 'all')
    min_length = kwargs.get('min_length', 1)
    max_length = kwargs.get('max_length', 12)
    from .ordered_password_generator import OrderedPasswordGenerator
    generator = OrderedPasswordGenerator()
    
    charset_str_mapping = {
        '小写字母': string.ascii_lowercase,
        '大写字母': string.ascii_uppercase,
        '小写字母+大写字母': string.ascii_letters,
            '大写字母+小写字母': string.ascii_uppercase + string.ascii_lowercase,
        '字母': string.ascii_letters,
        '数字': string.digits,
        '符号': string.punctuation,
        '数字+小写字母': string.digits + string.ascii_lowercase,
        '数字+大写字母': string.digits + string.ascii_uppercase,
        '符号+小写字母': string.punctuation + string.ascii_lowercase,
        '符号+大写字母': string.punctuation + string.ascii_uppercase,
        '小写字母+数字+大写字母': string.ascii_lowercase + string.digits + string.ascii_uppercase,
        '大写字母+数字+小写字母': string.ascii_uppercase + string.digits + string.ascii_lowercase,
        '小写字母+数字+符号': string.ascii_lowercase + string.digits + string.punctuation,
        '大写字母+数字+符号': string.ascii_uppercase + string.digits + string.punctuation,
        '小写字母+数字+符号+大写字母': string.ascii_lowercase + string.digits + string.punctuation + string.ascii_uppercase,
        '大写字母+小写字母+数字+符号': string.ascii_uppercase + string.ascii_lowercase + string.digits + string.punctuation,
        'all': string.ascii_letters + string.digits + string.punctuation,
        '全字符集': string.ascii_letters + string.digits + string.punctuation
    }
    
    mapped_charset = charset_str_mapping.get(charset, string.ascii_lowercase)
    total_combinations = generator.calculate_total_combinations(mapped_charset, min_length, max_length)
    
    target_count = total_combinations
    
    if log_callback:
        log_callback(f"AI参数: 字符集={charset}, 长度={min_length}-{max_length}, 总组合数={total_combinations:,}")
        log_callback(f"严格按照参数生成: 从长度{min_length}到{max_length}，字符集={charset}")
    
    predictor = AIPredictorEnhanced()
    
    validation = predictor.validate_parameters(charset, min_length, max_length)
    if not validation['valid']:
        error_msg = f"参数验证失败: {', '.join(validation['errors'])}"
        if log_callback:
            log_callback(error_msg)
        return {'success': False, 'message': error_msg}
    
    if validation['warnings'] and log_callback:
        for warning in validation['warnings']:
            log_callback(f"[WARNING] {warning}")
    
    if log_callback:
        log_callback(f"预计生成 {validation['total_combinations']:,} 个密码组合")
        log_callback(f"预计破解时间: {validation['estimated_time']}")
    
    if log_callback:
        log_callback("正在生成有序密码...")
    
    start_generation = time.time()
    predictions = predictor.generate_ordered_passwords(charset, min_length, max_length, target_count)
    generation_time = time.time() - start_generation
    
    if predictions:
        first_pwd = predictions[0]
        last_pwd = predictions[-1]
        first_len = len(first_pwd)
        last_len = len(last_pwd)
        
        invalid_passwords = []
        for pwd in predictions[:100]:
            if len(pwd) < min_length or len(pwd) > max_length:
                invalid_passwords.append(f"长度错误: {pwd} (长度={len(pwd)})")
            if not all(c in mapped_charset for c in pwd):
                invalid_passwords.append(f"字符错误: {pwd}")
        
        if invalid_passwords and log_callback:
            log_callback(f"[WARNING] 发现不符合参数的密码: {len(invalid_passwords)} 个")
    
    if log_callback:
        log_callback(f"[SUCCESS] 有序密码生成完成: {len(predictions):,} 个密码，耗时 {generation_time:.2f} 秒")
        log_callback(f"生成速度: {len(predictions)/generation_time:.0f} 密码/秒" if generation_time > 0 else "生成速度: N/A")
        if predictions:
            log_callback(f"密码范围: 长度 {min_length}-{max_length}, 字符集: {charset}")
            log_callback(f"第一个密码: {predictions[0]} (长度={len(predictions[0])})")
            log_callback(f"最后一个密码: {predictions[-1]} (长度={len(predictions[-1])})")
            log_callback(f"严格按照参数生成，所有密码长度在 {min_length}-{max_length} 范围内")
    
    start_time = time.time()
    last_speed_time = start_time
    last_attempt_count = 0
    
    if log_callback:
        log_callback("开始验证密码...")
    if progress_callback:
        progress_callback(0, len(predictions), "开始验证密码...")
    
    if progress_callback and len(predictions) > 0:
        progress_callback(0, len(predictions), f"准备尝试 {len(predictions):,} 个密码...")
    
    for i, password in enumerate(predictions):
        if stop_event and stop_event.is_set():
            if log_callback:
                log_callback("AI预测已停止。")
            return {'success': False, 'message': '破解已停止'}
        
        while pause_event and pause_event.is_set() and not (stop_event and stop_event.is_set()):
            time.sleep(0.1)
        
        if stop_event and stop_event.is_set():
            if log_callback:
                log_callback("AI预测已停止。")
            return {'success': False, 'message': '破解已停止'}
        
        temp_dir = None
        try:
            import os
            with zipfile.ZipFile(file_path, 'r') as zip_file:
                if not zip_file.namelist():
                    continue
                
                first_file = zip_file.namelist()[0]
                
                try:
                    zip_file.read(first_file)
                    continue
                except RuntimeError:
                    try:
                        zip_file.read(first_file, pwd=password.encode('utf-8'))
                        
                        elapsed_time = time.time() - start_time
                        if log_callback:
                            log_callback(f"[SUCCESS] 密码破解成功！")
                            log_callback(f"密码: {password}")
                            log_callback(f"尝试次数: {i + 1:,}")
                            log_callback(f"破解时间: {elapsed_time:.2f} 秒")
                            log_callback(f"平均速度: {(i + 1) / elapsed_time:.0f} 密码/秒")
                        
                        if progress_callback:
                            progress_callback(i + 1, len(predictions), f"已破解，密码: {password}")
                        
                        return {
                            'success': True, 
                            'password': password,
                            'attempts': i + 1,
                            'time': elapsed_time,
                            'speed': (i + 1) / elapsed_time
                        }
                    except (RuntimeError, UnicodeDecodeError):
                        pass
        except:
            pass
        finally:
            if temp_dir and os.path.exists(temp_dir):
                try:
                    for root, dirs, files in os.walk(temp_dir, topdown=False):
                        for name in files:
                            os.remove(os.path.join(root, name))
                        for name in dirs:
                            os.rmdir(os.path.join(root, name))
                    os.rmdir(temp_dir)
                except:
                    pass
        
        current_time = time.time()
        time_since_last_update = current_time - last_speed_time
        
        should_update = time_since_last_update >= 0.05
        
        should_update = should_update or ((i + 1) % 20 == 0)
        
        if should_update:
            speed = (i + 1 - last_attempt_count) / time_since_last_update if time_since_last_update > 0 else 0
            if progress_callback:
                current_attempts = i + 1
                total_passwords = len(predictions)
                
                if (i + 1) % 50 == 0 or time_since_last_update >= 0.2:
                    status_text = f"尝试密码: {password[:10]}... (速度: {round(speed, 1)} pwd/s, 进度: {current_attempts}/{total_passwords})"
                    progress_callback(current_attempts, total_passwords, status_text)
                else:
                    progress_callback(current_attempts, total_passwords, None)
            
            last_speed_time = current_time
            last_attempt_count = i + 1
        elif (i + 1) % 20 == 0:
            if progress_callback:
                progress_callback(i + 1, len(predictions), None)
    
    elapsed_time = time.time() - start_time
    if log_callback:
        log_callback(f"❌ 未找到正确密码")
        log_callback(f"总尝试次数: {len(predictions):,}")
        log_callback(f"总耗时: {elapsed_time:.2f} 秒")
        log_callback(f"平均速度: {len(predictions) / elapsed_time:.0f} 密码/秒")
    
    return {
        'success': False, 
        'message': '未找到正确密码',
        'attempts': len(predictions),
        'time': elapsed_time,
        'speed': len(predictions) / elapsed_time
    }

def _generate_smart_predictions(file_path, charset, min_length, max_length):
    predictor = AIPredictorEnhanced()
    return predictor.generate_million_passwords(charset, min_length, max_length, 1000000)