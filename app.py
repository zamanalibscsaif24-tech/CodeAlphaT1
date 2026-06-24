import streamlit as st
from translator import translate_text, get_supported_languages, detect_language
from gtts import gTTS
import io
import time # For timestamping history entries

# Page configuration
st.set_page_config(page_title="GlobalTalk Translator", page_icon="🌐", layout="centered")

# Cache the language list to improve performance and reduce API hits
@st.cache_data(ttl=3600) # Cache for 1 hour
def load_languages():
    """Loads supported languages and returns them as a dict {name: code} and {code: name}."""
    name_to_code = get_supported_languages() # Returns {'afrikaans': 'af', ...}
    code_to_name = {code: name for name, code in name_to_code.items()} # Returns {'af': 'afrikaans', ...}
    return name_to_code, code_to_name

# Initialize session state variables
if 'input_text_area_content' not in st.session_state:
    st.session_state.input_text_area_content = ""
if 'source_lang_name_selected' not in st.session_state:
    st.session_state.source_lang_name_selected = "Auto Detect"
if 'target_lang_name_selected' not in st.session_state:
    st.session_state.target_lang_name_selected = "English" # Default target
if 'translation_result' not in st.session_state:
    st.session_state.translation_result = None
if 'translation_history' not in st.session_state:
    st.session_state.translation_history = [] # Stores {'input': ..., 'source': ..., 'target': ..., 'output': ...}
if 'last_detected_lang' not in st.session_state:
    st.session_state.last_detected_lang = None

# Callback functions for selectboxes and text area to update session state
def update_source_lang():
    st.session_state.source_lang_name_selected = st.session_state.source_lang_selectbox

def update_target_lang():
    st.session_state.target_lang_name_selected = st.session_state.target_lang_selectbox

def update_input_text_area():
    st.session_state.input_text_area_content = st.session_state.input_text_key

def clear_input_text():
    st.session_state.input_text_area_content = ""
    st.session_state.translation_result = None # Clear previous translation too

def clear_history():
    st.session_state.translation_history = []

def swap_languages():
    current_source = st.session_state.source_lang_name_selected
    current_target = st.session_state.target_lang_name_selected

    if current_source == "Auto Detect":
        # Use the last detected language as the new target if it exists
        new_target = st.session_state.last_detected_lang if st.session_state.last_detected_lang else "English"
        st.session_state.source_lang_name_selected = current_target
        st.session_state.target_lang_name_selected = new_target
    else:
        st.session_state.source_lang_name_selected = current_target
        st.session_state.target_lang_name_selected = current_source
    
    st.session_state.translation_result = None
    st.rerun()

def main():
    st.title("🌐 GlobalTalk Pro Translator")
    
    # Sidebar for configuration
    st.sidebar.header("Settings")
    lang_name_to_code, lang_code_to_name = load_languages()
    lang_names = sorted(list(lang_name_to_code.keys()))
    
    # Language selection logic with formatting for better UI
    source_options = ["Auto Detect"] + [name.title() for name in lang_names]
    formatted_target_options = [name.title() for name in lang_names]
    
    # Find indices for current selections from session state
    try:
        source_index = source_options.index(st.session_state.source_lang_name_selected.title())
    except ValueError:
        source_index = 0 # Default to auto if not found
    
    try:
        target_index = formatted_target_options.index(st.session_state.target_lang_name_selected.title())
    except ValueError:
        target_index = formatted_target_options.index('English') if 'English' in formatted_target_options else 0

    st.session_state.source_lang_name_selected = st.sidebar.selectbox(
        "Source Language", 
        options=source_options, 
        index=source_index, 
        format_func=str.title,
        key="source_lang_selectbox",
        on_change=update_source_lang
    )
    st.session_state.target_lang_name_selected = st.sidebar.selectbox(
        "Target Language", 
        options=formatted_target_options, 
        index=target_index, 
        format_func=str.title,
        key="target_lang_selectbox",
        on_change=update_target_lang
    )

    source_lang_code = "auto" if st.session_state.source_lang_name_selected == "Auto Detect" else lang_name_to_code.get(st.session_state.source_lang_name_selected.lower())
    target_lang_code = lang_name_to_code.get(st.session_state.target_lang_name_selected.lower())

    # Main UI area
    st.button("🔄 Swap Languages", on_click=swap_languages, use_container_width=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Input")
        # Use session state for text area content
        st.session_state.input_text_area_content = st.text_area(
            "Enter text:", 
            height=200, 
            placeholder="Type something here...", 
            label_visibility="collapsed",
            value=st.session_state.input_text_area_content,
            key="input_text_key",
            on_change=update_input_text_area # Update session state on every change
        )

        # Character and Word Count
        input_char_count = len(st.session_state.input_text_area_content)
        input_word_count = len(st.session_state.input_text_area_content.split())
        st.caption(f"Characters: {input_char_count} | Words: {input_word_count}")

        # Clear Input button
        st.button("🗑️ Clear Input", on_click=clear_input_text)

    if st.button("Translate Now", type="primary"):
        input_text = st.session_state.input_text_area_content
        if input_text:
            with st.spinner(f"Translating to {st.session_state.target_lang_name_selected.title()}..."):
                try:
                    # Detect language if source is 'auto'
                    detected_source_lang_name = None
                    if source_lang_code == "auto":
                        detected_code = detect_language(input_text)
                        if detected_code:
                            detected_source_lang_name = lang_code_to_name.get(detected_code, detected_code)
                            st.session_state.last_detected_lang = detected_source_lang_name.title()
                            st.info(f"Detected language: **{st.session_state.last_detected_lang}**")
                        else:
                            st.warning("Could not reliably detect source language. Translating with 'auto' setting.")

                    translation = translate_text(input_text, source_lang_code, target_lang_code)
                    
                    # Store in history
                    st.session_state.translation_history.insert(0, { # Insert at beginning
                        'input': input_text,
                        'source_name': detected_source_lang_name.title() if detected_source_lang_name else st.session_state.source_lang_name_selected,
                        'target_name': st.session_state.target_lang_name_selected,
                        'output': translation,
                        'timestamp': time.strftime("%H:%M:%S")
                    })
                    # Keep history to a reasonable size, e.g., last 10 translations
                    st.session_state.translation_history = st.session_state.translation_history[:10]

                    st.session_state.translation_result = {
                        'text': translation,
                        'lang_name': st.session_state.target_lang_name_selected,
                        'lang_code': target_lang_code
                    }
                except Exception as e:
                    st.error(f"Translation Error: {e}")
                    st.session_state.translation_result = None
        else:
            st.warning("Please enter some text first!")

    with col2:
        st.markdown("### Translation")
        if st.session_state.translation_result and st.session_state.translation_result['text']:
            res = st.session_state.translation_result
            st.success(res['text'])
            # st.code provides a built-in "copy" button
            st.code(res['text'], language=None)
            
            # Download Button
            st.download_button(
                label="💾 Download Translation",
                data=res['text'],
                file_name=f"translated_{res['lang_name']}.txt",
                mime="text/plain"
            )

            # Text-to-Speech logic
            try:
                tts = gTTS(text=res['text'], lang=res['lang_code'])
                audio_fp = io.BytesIO()
                tts.write_to_fp(audio_fp)
                st.audio(audio_fp, format='audio/mp3')
            except Exception:
                st.info(f"Note: Audio playback is not supported for {res['lang_name'].title()}.") # Use st.info for less aggressive message
        elif st.session_state.input_text_area_content: # Use the session state input text
            st.info("Click 'Translate Now' to see the result.")
        else:
            st.info("Your translation will appear here.")

    st.divider()
    st.caption("Professional Translation Utility | Internship Task")

    # Translation History Section
    if st.session_state.translation_history:
        st.markdown("### Translation History")
        st.button("🗑️ Clear History", on_click=clear_history)
        with st.expander("View Past Translations"):
            for i, entry in enumerate(st.session_state.translation_history):
                st.markdown(f"**{i+1}. {entry['timestamp']}**")
                st.markdown(f"**{entry['source_name'].title()}** ➡️ **{entry['target_name'].title()}**")
                st.markdown(f"Input: `{entry['input'][:50]}{'...' if len(entry['input']) > 50 else ''}`") # Show first 50 chars
                st.markdown(f"Output: `{entry['output'][:50]}{'...' if len(entry['output']) > 50 else ''}`")
                
                # Buttons to re-use history
                col_hist_btn1, col_hist_btn2 = st.columns(2)
                with col_hist_btn1:
                    if st.button(f"Use as Input {i+1}", key=f"use_input_{i}"):
                        st.session_state.input_text_area_content = entry['input']
                        st.session_state.source_lang_name_selected = entry['source_name']
                        st.session_state.target_lang_name_selected = entry['target_name']
                        st.session_state.translation_result = None # Clear current result to force re-translation
                        st.rerun() # Rerun to update UI with new selections
                with col_hist_btn2:
                    if st.button(f"Use as Target {i+1}", key=f"use_target_{i}"):
                        st.session_state.input_text_area_content = entry['output'] # Use output as new input
                        st.session_state.source_lang_name_selected = entry['target_name'] # Output language becomes new source
                        st.session_state.target_lang_name_selected = "English" # Default target to English
                        st.session_state.translation_result = None
                        st.rerun()

if __name__ == "__main__":
    main()