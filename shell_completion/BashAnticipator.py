import argparse as ap
import os
import json
import shutil

import torch

from transformers import DataCollatorForLanguageModeling, TrainingArguments, Trainer
from transformers import GPT2Tokenizer, GPT2LMHeadModel
from datasets import Dataset
    


class BashGenerator:
    def __init__(self, settings=None, agent_name="bash_generator", save_path=None, init=True):
        if init:
            self.settings = settings if settings else self._get_default_settings()
            self.settings['agent_name'] = settings['agent_name'] if settings.get('agent_name', None) else agent_name
            self.settings['save_path'] = settings['save_path'] if settings.get('save_path', None) else save_path if save_path else os.path.join(os.getcwd(), self.settings['agent_name'])

            self.tokenizer = self._init_tokenizer()
            self.model = self._init_model()

        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model.to(self.device)

    def generate(self, prompt, max_length=50):
        """Génère une complétion bash"""
        
        input_ids = self.tokenizer.encode(prompt, return_tensors="pt").to(self.device)
        
        output = self.model.generate(
            input_ids,
            max_length=max_length,
            num_beams=1,
            temperature=0.7,
            top_p=0.9,
        )
        
        generated_text = self.tokenizer.decode(output[0], skip_special_tokens=True)
        
        return generated_text

    def train(self, dataset, num_epochs=3):
        """
            dataset: list[str]
        """

        # Dataset
        dataset = Dataset.from_dict({'text': dataset})
        dataset = dataset.map(
            lambda x: self.tokenizer(x['text'], truncation=True, max_length=128),
            batched=True
        )

        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False
        )

        # Training args
        training_args = TrainingArguments(
            output_dir="./temp",
            overwrite_output_dir=True,
            num_train_epochs=num_epochs,
            per_device_train_batch_size=8,
            logging_steps=50,
            learning_rate=5e-5,
            warmup_steps=100,
            weight_decay=0.01,
            save_strategy="no",
        )

        # Trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            data_collator=data_collator,
            train_dataset=dataset,
        )
        trainer.train()
        
        # Sauvegarde manuelle
        self.save(self.settings['save_path'])


    def preprocess(self, dataset):
        return dataset

    def save(self, save_path):
        if os.path.exists(self.save_path):
            shutil.rmtree(self.save_path)
        os.makedirs(save_path)
        
        self.model.save_pretrained(f"{save_path}/model")
        self.tokenizer.save_pretrained(f"{save_path}/tokenizer")

        with open(f"{save_path}/settings.json", 'w') as f:
            json.dump(self.settings, f)


    @staticmethod
    def load(agent_path):
        generator = BashGenerator(init=False)

        settings_path = os.path.join(agent_path, 'settings.json')
        model_path = os.path.join(agent_path, 'model')
        tokenizer_path = os.path.join(agent_path, 'tokenizer')

        generator.settings = generator.load_settings(settings_path)
        generator.model = generator.load_model(model_path)
        generator.tokenizer = generator.load_tokenizer(tokenizer_path)
        return generator

    def load_settings(self, settings_path):
        with open(settings_path, 'r') as f:
            settings = json.load(f)
        return settings

    def load_model(self, model_path):
        match self.settings.get('model', None):
            case 'gpt2':
                return GPT2LMHeadModel.from_pretrained(model_path)
            case _:
                return None

    def load_tokenizer(self, tokenizer_path):
        match self.settings.get('tokenizer', None):
            case 'gpt2':
                return GPT2Tokenizer.from_pretrained(tokenizer_path)
            case _:
                return None


    def _get_default_settings(self):
        settings = {
            'model': 'gpt2',
            'tokenizer': 'gpt2'
        }
        return settings


    def _init_tokenizer(self):
        tokenizer_type = self.settings['tokenizer']

        match tokenizer_type:
            case 'gpt2':
                return GPT2Tokenizer.from_pretrained('gpt2')
            case _:
                return None


    def _init_model(self):
        model_type = self.settings['model']

        match model_type:
            case 'gpt2':
                return GPT2LMHeadModel.from_pretrained('gpt2')
            case _:
                return None



####################################################################
###########                  MAIN USAGE                  ###########


def InputParsing():
    parser = ap.ArgumentParser()
    parser.add_argument('-df', type=str, help='dataframe path')
    return parser.parse_args()





if __name__ == "__main__":
    try:
        generator = BashGenerator()




    except Exception as error:
        print(error)