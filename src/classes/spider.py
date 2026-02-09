import time

import requests
from bs4 import BeautifulSoup

from src.classes.qdrant_manager import QdrantManager
from src.object_projects import qdrant_manager


class Spider:

    def __init__(self, qdrant_manager: QdrantManager):
        self.qdrant_manager = qdrant_manager
        self.site_url = 'https://minimalistbaker.com/recipe-index/'


    def parse(self, recipe_limit: str = None):
        page_number = 1
        recipe_number = 1

        while True:
            site = requests.get(self.site_url + f'?fwp_paged={page_number}')
            site_html = BeautifulSoup(site.content, 'html.parser')
            recipes = site_html.select('.post-summary__title a')

            if len(recipes):
                for recipe in recipes:
                    if recipe_limit is None or recipe_number <= recipe_limit:
                        recipe_site = requests.get(recipe.attrs['href'])
                        recipe_site_html = BeautifulSoup(recipe_site.content, 'html.parser')

                        recipe_title = recipe.text
                        recipe_text = ''.join(p.text for p in recipe_site_html.select('.entry-content p')) + " " + recipe_title
                        recipe_url = recipe.attrs['href']
                        self.qdrant_manager.add_document(title=recipe_title, text=recipe_text, url=recipe_url)

                        recipe_number +=1
                    else:
                        return 0

                page_number += 1
            else:
                return 0


    def see_changes(self):
        page_number = 1
        recipe_count = 0

        document_count = self.qdrant_manager.get_document_count()
        print(document_count)

        while True:
            site = requests.get(self.site_url + f'?fwp_paged={page_number}')
            site_html = BeautifulSoup(site.content, 'html.parser')
            recipes = site_html.select('.post-summary__title a')
            if len(recipes):
                recipe_count += len(recipes)
                page_number += 1
                print(recipe_count)
            else:
                self.parse(recipe_count-document_count)
                return 0





if __name__ == '__main__':
    while True:
        spider = Spider(qdrant_manager)
        spider.see_changes()
        time.sleep(20)
























    
