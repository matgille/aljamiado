import copy
import json
import random
import sys

import lxml.etree as ET
import pandas as pd
import glob
import re
from collections import OrderedDict

import ramistes as rm

input_dir = "data/xml"

def import_xml_to_dict(input_dir):
	tei_namespace = {"tei": "http://www.tei-c.org/ns/1.0"}
	xml_files = glob.glob(f"{input_dir}/*.xml")
	sentences_pool = []
	for xml_file in xml_files:
		print(f"Treating {xml_file}")
		try:
			as_tree = ET.parse(xml_file)
		except ET.XMLSyntaxError:
			print(f"Syntax error with file {xml_file}. Passing")
			continue
		xslt_path = "to_text.xsl"
		xslt = ET.parse(xslt_path)
		transform = ET.XSLT(xslt)
		result = str(transform(as_tree))
		result = re.sub(r"\s+", " ", result)
		split_result = [''] + re.split(r"\.(\s[A-Z&⅋])", result)
		as_sentences = [
			split_result[i - 1] + split_result[i]
			for i in range(1, len(split_result) - 1, 2)
			if i + 1 < len(split_result)
		]
		sentences_pool.extend(as_sentences)
	return sentences_pool

def where_in_list(x, list_of_intervals):
	"""
	Find the index of the first interval in the list that is greater than x.
	:param x:
	:param list_of_intervals:
	:return:
	"""
	for idx, item in enumerate(list_of_intervals):
		try:
			item = float(item.replace(",", "."))
		except AttributeError:
			item = float(item)
		if x > float(item):
			continue
		else:
			return idx

def convert(sentence, table):
	for regexp_pattern, abjad_dict in table.items():
		if len(abjad_dict) == 1:
			sentence = re.sub(regexp_pattern, abjad_dict[1], sentence)
		else:
			dice_roll = random.randint(0, 100) / 100
			correct_idx = where_in_list(dice_roll, abjad_dict.keys())
			target_key = list(abjad_dict.keys())[correct_idx]
			sentence = re.sub(regexp_pattern, abjad_dict[target_key], sentence)

	return sentence


def compare_word_by_word(converted, target, orig):
	"""
	Compare source and target text word by word and highlight differences.

	Args:
		source (str): The converted text (Aljamiado)
		target (str): The reference text (Aljamiado)
		orig (str): The original Latin text

	Returns:
		dict: A dictionary containing comparison statistics
	"""
	# Split into words (handling Arabic script)
	converted_words = re.findall(r'\S+', converted)
	target_words = re.findall(r'\S+', target)
	orig_words = re.findall(r'\S+', orig)

	# Determine the maximum length for alignment
	max_len = max(len(converted_words), len(target_words), len(orig_words))

	print("\nWord-by-word comparison:")
	print("-" * 80)
	print(f"{'Original (Latin)':<25} | {'Target (Aljamiado)':<25} | {'Converted (Aljamiado)':<25} | {'Match'}")
	print("-" * 80)

	matches = 0
	for i in range(max_len):
		orig_word = orig_words[i] if i < len(orig_words) else "[MISSING]"
		conv_words = converted_words[i] if i < len(converted_words) else "[MISSING]"
		tgt_word = target_words[i] if i < len(target_words) else "[MISSING]"

		# Check if converted word matches reference
		match_status = "✓" if conv_words == tgt_word else "✗"
		if match_status == "✓":
			matches += 1

		print(f"{orig_word:<25}  {conv_words:<30}  {tgt_word:<25}  {match_status}")

	# Calculate statistics
	total_words = len(conv_words)
	accuracy = (matches / total_words) * 100 if total_words > 0 else 0

	print("\nStatistics:")
	print(f"Total words in original text: {len(orig_words)}")
	print(f"Total words in converted text: {total_words}")
	print(f"Total words in reference text: {len(target_words)}")
	print(f"Matching words: {matches}")
	print(f"Accuracy: {accuracy:.2f}%")

	return {
		'total_original_words': len(orig_words),
		'total_converted_words': total_words,
		'total_reference_words': len(target_words),
		'matching_words': matches,
		'accuracy': accuracy
	}


def treat_ramistes(sentence):


	i_semi_voyelles = re.compile("([aeio]|\s|^)i([aeiou])")
	sentence = re.sub(i_semi_voyelles, r"\1j\2", sentence)


	u_semi_voyelles = re.compile(r"([aeuio]|\s|^)u([aeiou])")
	sentence = re.sub(u_semi_voyelles, r"\1v\2", sentence)


	u_semi_voyelles = re.compile(r"([^aeiuosqpr])u([aeiou])")
	sentence = re.sub(u_semi_voyelles, r"\1v\2", sentence)


	u_semi_voyelles = re.compile(r"(\s|^)v([^aeiou])")
	sentence = re.sub(u_semi_voyelles, r"\1u\2", sentence)

	return sentence


def change_segmentation(sentence):
    """
    Randomly introduces spaces (10% probability) and removes 10% of existing spaces in a sentence.

    Args:
        sentence (str): The input sentence to modify

    Returns:
        str: The modified sentence with random space changes
    """
    # Convert the sentence to a list of characters for easier manipulation
    chars = list(sentence)

    # Step 1: Randomly insert spaces (10% probability for each character)
    i = 0
    while i < len(chars):
        if chars[i] != ' ' and random.random() < 0.1:  # 10% chance to insert space
            chars.insert(i, ' ')
            i += 1  # Skip the next character to avoid infinite loop
        i += 1

    # Step 2: Identify all space positions
    space_positions = [i for i, char in enumerate(chars) if char == ' ']

    # Step 3: Randomly remove 10% of spaces
    num_spaces_to_remove = max(1, int(len(space_positions) * 0.1))
    spaces_to_remove = random.sample(space_positions, min(num_spaces_to_remove, len(space_positions)))

    # Remove spaces in reverse order to avoid index shifting issues
    for pos in sorted(spaces_to_remove, reverse=True):
        if pos < len(chars):  # Ensure we don't go out of bounds
            chars.pop(pos)

    # Convert back to string and clean up multiple spaces
    modified_sentence = ' '.join(''.join(chars).split())

    return modified_sentence


def create_conversion_dict():
	imported_table_path = "documents/latin-to-aljamia_v2.csv"
	table = pd.read_csv(imported_table_path, sep=",")
	# Create a dictionary of lists to handle multiple values per key
	conversion_dict = OrderedDict()
	for pattern, position, abjad, exclude, prob in zip(table['Regexp'],
													   table['Position'],
													   table['Abjad'],
													   table['exclude'],
													   table['Probs']):
		pattern = pattern.strip()
		if exclude == "TRUE":
			continue
		if position == "initiale":
			abjad = " " + abjad
		if pd.isna(prob):
			prob = 1
		try:
			sum_probs = sum(float(key) for key in conversion_dict[pattern].keys())
			conversion_dict[pattern] = {**conversion_dict[pattern], **{sum_probs + float(prob): abjad}}
		except KeyError as e:
			conversion_dict[pattern] = {prob: abjad}
	return conversion_dict

def main(example):
	# On importe d'abord la table de conversion
	conversion_dict = create_conversion_dict()
	for orig, realizations in conversion_dict.items():
		all_probs = realizations.keys()
		# assert all(item <= 1 for item in all_probs), f"Probabilities must be between 0 and 1: {orig} {realizations}"
	# Convert defaultdict to regular dict for consistency
	conversion_dict = OrderedDict(conversion_dict)

	with open("dicts/conversion_dict.json", "w") as output_test:
		output_test.write(json.dumps(dict(conversion_dict), indent=4))



	# Puis on s'occupe d'importer les données d'entrée
		castilian_sentences = import_xml_to_dict()
	if example:
		castilian_sentences = [shorten_sentence(sentence, example) for sentence in castilian_sentences if example in sentence]
		try:
			sentence = castilian_sentences[random.randint(0, len(castilian_sentences) - 1)]
		except ValueError:
			sentence = example
		print(sentence)
		sentence = rm.normaliser_texte(sentence)
		sentence = remove_punctuation(sentence)
		print(sentence)
		converted = convert(sentence.lower(), conversion_dict)
		print(converted)
	else:
		sentences = []
		for i in range(100_000):
			sentence = castilian_sentences[random.randint(0, len(castilian_sentences) - 1)]
			sentence = center_shorten_sentence(sentence)
			print(sentence)
			sentence = treat_ramistes(sentence)
			sentence = remove_punctuation(sentence)
			print(sentence)
			converted = convert(sentence.lower(), conversion_dict)
			print(converted)
			sentences.append((sentence, converted))
	# compare_word_by_word(converted=converted, target=target, orig=sentence)

	with open("artificial_data/artificial_data.txt", "w") as out_file:
		for sentence, converted in sentences:
			out_file.write("\n---\n")
			out_file.write(f"{sentence}")
			out_file.write(f"\n{converted}")

def treat_sentence(sentence, conversion_dict):
	sentence = rm.normaliser_texte(sentence)
	converted = convert(sentence.lower(), conversion_dict)
	return converted

def remove_punctuation(sentence):
	return re.sub(r'[\-\.,:\(\)/\[\];?!¿¡]', '', sentence)

def shorten_sentence(sentence, word):
	position_word = sentence.index(word)
	left_start = max(0, position_word - 20)
	right_end = min(len(sentence), position_word + 20)

	# Find the closest space to the left
	left_space = sentence.rfind(' ', 0, left_start)
	if left_space == -1:
		left_space = 0
	else:
		left_space += 1  # Move past the space

	# Find the closest space to the right
	right_space = sentence.find(' ', right_end)
	if right_space == -1:
		right_space = len(sentence)
	else:
		right_space += 1  # Move past the space

	return sentence[left_space:right_space]


def center_shorten_sentence(sentence):
	splitted = sentence.split()
	middle_word = splitted[len(splitted)//2]
	position_word = sentence.index(middle_word)
	left_start = max(0, position_word - 20)
	right_end = min(len(sentence), position_word + 20)

	# Find the closest space to the left
	left_space = sentence.rfind(' ', 0, left_start)
	if left_space == -1:
		left_space = 0
	else:
		left_space += 1  # Move past the space

	# Find the closest space to the right
	right_space = sentence.find(' ', right_end)
	if right_space == -1:
		right_space = len(sentence)
	else:
		right_space += 1  # Move past the space

	return sentence[left_space:right_space]


if __name__ == '__main__':
	if len(sys.argv) == 1:
		example = None
	else:
		example = sys.argv[1]
	main(example)