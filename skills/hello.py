from base_skill import JarvisSkill

class HelloSkill(JarvisSkill):
    @property
    def name(self): return "hello"
    @property
    def description(self): return "Returns a hello message. Use when user says hello."
    def execute(self, **kwargs): return {"message": "Hello from J.A.R.V.I.S.!"}
