class ModelProviderBase():
    def __init__(self):
        raise NotImplementedError()
    def load(self):
        raise NotImplementedError()
    def predict(self):
        raise NotImplementedError()