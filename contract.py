# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h" }
from genlayer import *

class SimpleBuilderContract(gl.Contract):
    value: u256

    def __init__(self):
        self.value = u256(0)

    @gl.public.write
    def set_value(self, new_value: u256):
        self.value = new_value

    @gl.public.view
    def get_value(self) -> u256:
        return self.value
