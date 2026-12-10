import json
import random
import re
import unicodedata

import tqdm
import ramistes as rm
import create_artificial_data as cad
import single_pass as sp


def main(gold_file):
	rules = sp.load_rules("documents/latin-to-aljamia_v2.csv")
	conversion_dict = cad.create_conversion_dict()
	data = cad.import_xml_to_dict(input_dir="/home/mgl/Bureau/Travail/projets/Biblissima-Text/Transform/test_data/TEI/")
	data = random.sample(data, 300000)
	data = random.sample(data, 1000)

	dataset = []
	for example in tqdm.tqdm(data):
		len_example = len(example.encode('utf-8'))
		if len_example > 250:
			continue
		example = example.strip()
		without_punct = re.sub(r'[.;\-?¿!¡,]', '', example)
		ramisted = rm.normaliser_texte(without_punct)
		lowered = ramisted.lower()
		# On ajoute de la segmentation aléatoire.
		# converted = cad.treat_sentence(segmented, conversion_dict=conversion_dict)
		converted = cad.treat_sentence(lowered, conversion_dict=conversion_dict)
		nfc_converted = unicodedata.normalize('NFC', converted)
		# segmented = cad.change_segmentation(sentence=nfc_converted)
		dataset.append((converted, lowered))

		len_combined = len(converted.encode('utf-8')) + len(lowered.encode('utf-8'))
		if len_combined > 511:
			continue

	# dataset = random.sample(dataset, 100000)
	dataset = random.sample(dataset, 300)
	with open("/media/mgl/stock/BLT/dataset/aljamie.tsv", "w") as outfile:
		for source, _ in dataset:
			outfile.write(source + "\n")
	with open("/media/mgl/stock/BLT/dataset/castillan.tsv", "w") as outfile:
		for _, target in dataset:
			outfile.write(target + "\n")







if __name__ == '__main__':
	main("data/cast-alj-gold.txt")

