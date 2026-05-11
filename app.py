# app.py
import os
import json
import cv2
from flask import (
    Flask, render_template, request, jsonify,
    session, redirect, url_for, flash, send_file
)
from config import Config
from modules.auth import (
    authenticate_user, register_user,
    login_required, admin_required, get_current_user
)
from modules.upload_handler import handle_upload
from modules.enhancer import apply_all_enhancements
from modules.preview_generator import generate_preview, image_to_base64, create_thumbnail
from modules.validators import validate_enhancement_params
from modules.history_manager import (
    save_processing_history, get_user_history,
    delete_history_entry, save_preset, get_user_presets, delete_preset
)
from modules.admin_manager import (
    get_dashboard_stats, get_recent_activity,
    get_system_logs, get_all_users, toggle_user_status,
    reset_user_password, delete_user, clear_old_logs
)
from modules.db_handler import execute_query, update_record, log_system_event


# Initialize app
app = Flask(__name__)
app.config.from_object(Config)
Config.init_directories()


# ===========================
# Context Processor
# ===========================

@app.context_processor
def inject_user():
    """Make current user available in all templates"""
    return {'current_user': get_current_user()}


# ===========================
# Main Routes
# ===========================

@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')


@app.route('/editor')
def editor():
    """Enhancement editor page"""
    file_id = request.args.get('file_id')
    presets = []
    
    if 'user_id' in session:
        presets = get_user_presets(session['user_id'])
    
    return render_template('editor.html',
                         file_id=file_id,
                         presets=presets,
                         param_limits=Config.PARAM_LIMITS,
                         default_params=Config.DEFAULT_PARAMS)


@app.route('/batch')
def batch():
    """Batch processing page"""
    return render_template('batch.html',
                         param_limits=Config.PARAM_LIMITS,
                         default_params=Config.DEFAULT_PARAMS)


# ===========================
# Auth Routes
# ===========================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please fill in all fields.', 'danger')
            return render_template('login.html')
        
        user = authenticate_user(username, password)
        
        if user:
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Welcome back, {username}!', 'success')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        
        errors = []
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters.')
        if not email or '@' not in email:
            errors.append('Please enter a valid email.')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm:
            errors.append('Passwords do not match.')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('register.html')
        
        success, result = register_user(username, email, password)
        
        if success:
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash(result, 'danger')
    
    return render_template('register.html')


@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ===========================
# API Routes
# ===========================

@app.route('/api/upload', methods=['POST'])
def api_upload():
    """Handle image upload"""
    if 'image' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['image']
    user_id = session.get('user_id')
    
    success, message, data = handle_upload(file, user_id)
    
    if not success:
        return jsonify({'error': message}), 400
    
    # Generate initial preview
    image_record = execute_query(
        "SELECT original_path FROM images WHERE uuid = ?",
        (data['file_id'],),
        fetch_one=True
    )
    
    original_b64 = None
    if image_record:
        original_b64, _ = generate_preview(image_record['original_path'])
    
    return jsonify({
        'success': True,
        'file_id': data['file_id'],
        'filename': data['filename'],
        'file_size': data['file_size'],
        'original_preview': original_b64
    })


@app.route('/api/preview', methods=['POST'])
def api_preview():
    """Generate enhancement preview"""
    data = request.get_json()
    
    if not data or 'file_id' not in data:
        return jsonify({'error': 'No file ID provided'}), 400
    
    file_id = data['file_id']
    params = data.get('params', Config.DEFAULT_PARAMS)
    
    # Validate params
    valid, errors, validated_params = validate_enhancement_params(params)
    if not valid:
        return jsonify({'error': 'Invalid parameters', 'details': errors}), 400
    
    # Get image path
    image_record = execute_query(
        "SELECT original_path FROM images WHERE uuid = ?",
        (file_id,),
        fetch_one=True
    )
    
    if not image_record:
        return jsonify({'error': 'Image not found'}), 404
    
    # Generate preview
    original_b64, enhanced_b64 = generate_preview(
        image_record['original_path'],
        validated_params
    )
    
    if original_b64 is None:
        return jsonify({'error': 'Failed to process image'}), 500
    
    return jsonify({
        'success': True,
        'original_preview': original_b64,
        'enhanced_preview': enhanced_b64
    })


@app.route('/api/enhance', methods=['POST'])
def api_enhance():
    """Apply full enhancement and prepare for download"""
    data = request.get_json()
    
    if not data or 'file_id' not in data:
        return jsonify({'error': 'No file ID provided'}), 400
    
    file_id = data['file_id']
    params = data.get('params', Config.DEFAULT_PARAMS)
    
    # Validate params
    valid, errors, validated_params = validate_enhancement_params(params)
    if not valid:
        return jsonify({'error': 'Invalid parameters', 'details': errors}), 400
    
    # Get image record
    image_record = execute_query(
        "SELECT * FROM images WHERE uuid = ?",
        (file_id,),
        fetch_one=True
    )
    
    if not image_record:
        return jsonify({'error': 'Image not found'}), 404
    
    # Load full-resolution image
    image = cv2.imread(image_record['original_path'])
    if image is None:
        return jsonify({'error': 'Failed to load image'}), 500
    
    # Apply enhancements
    try:
        enhanced, processing_time = apply_all_enhancements(image, validated_params)
    except Exception as e:
        log_system_event('ERROR', 'enhance', f'Processing failed: {str(e)}')
        return jsonify({'error': 'Enhancement processing failed'}), 500
    
    # Save enhanced image
    original_dir = os.path.dirname(image_record['original_path'])
    enhanced_filename = f"enhanced_{image_record['original_filename']}"
    
    # Keep original extension
    ext = image_record['original_filename'].rsplit('.', 1)[-1].lower()
    enhanced_path = os.path.join(original_dir, f"enhanced.{ext}")
    
    cv2.imwrite(enhanced_path, enhanced)
    
    # Update database
    update_record(
        'images',
        {
            'enhanced_path': enhanced_path,
            'status': 'enhanced',
            'processed_at': __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        'uuid = ?',
        (file_id,)
    )
    
    # Save to history if user is logged in
    user_id = session.get('user_id')
    if user_id:
        save_processing_history(
            image_record['image_id'],
            user_id,
            validated_params,
            processing_time
        )
    
    log_system_event('INFO', 'enhance', f'Image enhanced: {file_id}', {
        'processing_time_ms': processing_time,
        'params': validated_params
    })
    
    # Generate preview of enhanced
    enhanced_thumb = create_thumbnail(enhanced)
    enhanced_b64 = image_to_base64(enhanced_thumb)
    
    return jsonify({
        'success': True,
        'processing_time_ms': processing_time,
        'enhanced_preview': enhanced_b64,
        'download_ready': True
    })


@app.route('/api/download/<file_id>')
def api_download(file_id):
    """Download enhanced image"""
    image_record = execute_query(
        "SELECT * FROM images WHERE uuid = ?",
        (file_id,),
        fetch_one=True
    )
    
    if not image_record:
        return jsonify({'error': 'Image not found'}), 404
    
    # Use enhanced if available, otherwise original
    file_path = image_record['enhanced_path'] or image_record['original_path']
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    # Download filename
    original_name = image_record['original_filename']
    name, ext = os.path.splitext(original_name)
    download_name = f"enhanced_{name}{ext}"
    
    log_system_event('INFO', 'download', f'File downloaded: {file_id}')
    
    return send_file(
        file_path,
        as_attachment=True,
        download_name=download_name,
        mimetype=image_record['mime_type']
    )


@app.route('/api/batch/upload', methods=['POST'])
def api_batch_upload():
    """Handle batch image upload"""
    if 'images' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('images')
    user_id = session.get('user_id')
    
    results = []
    for file in files:
        success, message, data = handle_upload(file, user_id)
        results.append({
            'filename': file.filename,
            'success': success,
            'message': message,
            'file_id': data['file_id'] if data else None
        })
    
    return jsonify({
        'success': True,
        'results': results,
        'total': len(files),
        'successful': sum(1 for r in results if r['success'])
    })


@app.route('/api/batch/process', methods=['POST'])
def api_batch_process():
    """Process batch of images"""
    data = request.get_json()
    
    if not data or 'file_ids' not in data:
        return jsonify({'error': 'No file IDs provided'}), 400
    
    file_ids = data['file_ids']
    params = data.get('params', Config.DEFAULT_PARAMS)
    
    # Validate params
    valid, errors, validated_params = validate_enhancement_params(params)
    if not valid:
        return jsonify({'error': 'Invalid parameters', 'details': errors}), 400
    
    results = []
    for file_id in file_ids:
        try:
            image_record = execute_query(
                "SELECT * FROM images WHERE uuid = ?",
                (file_id,),
                fetch_one=True
            )
            
            if not image_record:
                results.append({'file_id': file_id, 'success': False, 'error': 'Not found'})
                continue
            
            image = cv2.imread(image_record['original_path'])
            if image is None:
                results.append({'file_id': file_id, 'success': False, 'error': 'Load failed'})
                continue
            
            enhanced, proc_time = apply_all_enhancements(image, validated_params)
            
            ext = image_record['original_filename'].rsplit('.', 1)[-1].lower()
            enhanced_path = os.path.join(
                os.path.dirname(image_record['original_path']),
                f"enhanced.{ext}"
            )
            cv2.imwrite(enhanced_path, enhanced)
            
            update_record(
                'images',
                {'enhanced_path': enhanced_path, 'status': 'enhanced'},
                'uuid = ?',
                (file_id,)
            )
            
            results.append({
                'file_id': file_id,
                'success': True,
                'processing_time_ms': proc_time
            })
            
        except Exception as e:
            results.append({'file_id': file_id, 'success': False, 'error': str(e)})
    
    return jsonify({
        'success': True,
        'results': results,
        'processed': sum(1 for r in results if r['success']),
        'total': len(file_ids)
    })


# ===========================
# History Routes
# ===========================

@app.route('/history')
@login_required
def history():
    """Processing history page"""
    page = request.args.get('page', 1, type=int)
    records, total, total_pages = get_user_history(session['user_id'], page)
    
    return render_template('history.html',
                         history=records,
                         page=page,
                         total=total,
                         total_pages=total_pages)


@app.route('/api/history/delete/<int:history_id>', methods=['DELETE'])
@login_required
def api_delete_history(history_id):
    """Delete history entry"""
    delete_history_entry(history_id, session['user_id'])
    return jsonify({'success': True})


@app.route('/api/preset/save', methods=['POST'])
@login_required
def api_save_preset():
    """Save enhancement preset"""
    data = request.get_json()
    name = data.get('name', '').strip()
    params = data.get('params', {})
    
    if not name:
        return jsonify({'error': 'Preset name required'}), 400
    
    preset_id = save_preset(session['user_id'], name, params)
    return jsonify({'success': True, 'preset_id': preset_id})


@app.route('/api/preset/delete/<int:preset_id>', methods=['DELETE'])
@login_required
def api_delete_preset(preset_id):
    """Delete preset"""
    delete_preset(preset_id, session['user_id'])
    return jsonify({'success': True})


# ===========================
# Admin Routes
# ===========================

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    stats = get_dashboard_stats()
    activity = get_recent_activity()
    return render_template('admin/dashboard.html', stats=stats, activity=activity)


@app.route('/admin/logs')
@admin_required
def admin_logs():
    """Admin logs page"""
    page = request.args.get('page', 1, type=int)
    level = request.args.get('level')
    module = request.args.get('module')
    
    logs, total, total_pages = get_system_logs(page, 20, level, module)
    
    return render_template('admin/logs.html',
                         logs=logs,
                         page=page,
                         total=total,
                         total_pages=total_pages,
                         current_level=level,
                         current_module=module)


@app.route('/admin/users')
@admin_required
def admin_users():
    """Admin user management"""
    page = request.args.get('page', 1, type=int)
    users, total, total_pages = get_all_users(page)
    
    return render_template('admin/users.html',
                         users=users,
                         page=page,
                         total=total,
                         total_pages=total_pages)


@app.route('/admin/user/toggle/<int:user_id>', methods=['POST'])
@admin_required
def admin_toggle_user(user_id):
    """Toggle user status"""
    toggle_user_status(user_id)
    flash('User status updated.', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    """Delete user"""
    success, message = delete_user(user_id)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'danger')
    return redirect(url_for('admin_users'))


@app.route('/admin/logs/clear', methods=['POST'])
@admin_required
def admin_clear_logs():
    """Clear old logs"""
    days = request.form.get('days', 90, type=int)
    clear_old_logs(days)
    flash(f'Logs older than {days} days cleared.', 'success')
    return redirect(url_for('admin_logs'))


# ===========================
# Error Handlers
# ===========================

@app.errorhandler(404)
def not_found(e):
    """404 handler"""
    return render_template('base.html', error="Page not found"), 404


@app.errorhandler(413)
def too_large(e):
    """413 handler"""
    return jsonify({'error': 'File too large'}), 413


@app.errorhandler(500)
def server_error(e):
    """500 handler"""
    return render_template('base.html', error="Internal server error"), 500


# ===========================
# Run
# ===========================

if __name__ == '__main__':
    from setup_db import create_database
    
    # Initialize database
    if not os.path.exists(Config.DATABASE_PATH):
        create_database()
    
    print("=" * 50)
    print("  IMAGE ENHANCER - Starting Server")
    print("=" * 50)
    print(f"  URL: http://127.0.0.1:5000")
    print(f"  Admin: {Config.DEFAULT_ADMIN_USERNAME} / {Config.DEFAULT_ADMIN_PASSWORD}")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)