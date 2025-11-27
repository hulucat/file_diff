document.addEventListener('DOMContentLoaded', () => {
    const uploadForm = document.getElementById('uploadForm');
    const loadingDiv = document.getElementById('loading');
    const errorDiv = document.getElementById('error');
    const diffResultsDiv = document.getElementById('diffResults');

    uploadForm.addEventListener('submit', async (event) => {
        event.preventDefault(); // Prevent default form submission

        loadingDiv.style.display = 'block'; // Show loading message
        errorDiv.style.display = 'none'; // Hide any previous errors
        diffResultsDiv.innerHTML = ''; // Clear previous results

        const formData = new FormData(uploadForm);

        try {
            const response = await fetch('/upload_and_compare', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.message || '文件上传或比较失败');
            }

            const result = await response.json();
            console.log('Comparison Result:', result);

            diffResultsDiv.innerHTML = `<h2>文件差异比较结果</h2>`;
            const diffNavigationDiv = document.getElementById('diff-navigation');
            diffNavigationDiv.innerHTML = ''; // Clear previous navigation
            diffNavigationDiv.style.display = 'none';

            if (result.diff_results && result.diff_results.length > 0) {
                diffNavigationDiv.style.display = 'block';
                const pageContainers = [];

                result.diff_results.forEach((unit_diff, unit_index) => {
                    const pageContainer = document.createElement('div');
                    pageContainer.classList.add('diff-page-container');
                    pageContainer.id = `diff-unit-${unit_index}`; // Assign an ID for navigation

                    let headerText = '';
                    let file1Index = unit_diff.index1 !== -1 ? unit_diff.index1 + 1 : '-';
                    let file2Index = unit_diff.index2 !== -1 ? unit_diff.index2 + 1 : '-';

                    if (unit_diff.type === 'equal') {
                        headerText = `第 ${file1Index} 页/段 (相同)`;
                    } else if (unit_diff.type === 'replace') {
                        headerText = `第 ${file1Index} 页/段 vs 第 ${file2Index} 页/段 (内容不同)`;
                    } else if (unit_diff.type === 'delete') {
                        headerText = `文件A 第 ${file1Index} 页/段 (已删除)`;
                        file2Index = '-'; // No corresponding page in file2
                    } else if (unit_diff.type === 'insert') {
                        headerText = `文件B 第 ${file2Index} 页/段 (已新增)`;
                        file1Index = '-'; // No corresponding page in file1
                    }

                    const headerDiv = document.createElement('div');
                    headerDiv.classList.add('diff-header');
                    headerDiv.innerHTML = `<span>${headerText}</span>`;
                    pageContainer.appendChild(headerDiv);

                    const contentWrapper = document.createElement('div');
                    contentWrapper.classList.add('diff-content-wrapper');

                    const column1 = document.createElement('div');
                    column1.classList.add('diff-column');
                    const column2 = document.createElement('div');
                    column2.classList.add('diff-column');

                    // Synchronize scrolling
                    let scrollingTimer;
                    const syncScroll = (scrolledColumn, otherColumn) => {
                        clearTimeout(scrollingTimer);
                        scrollingTimer = setTimeout(() => {
                            otherColumn.scrollTop = scrolledColumn.scrollTop;
                            otherColumn.scrollLeft = scrolledColumn.scrollLeft;
                        }, 10);
                    };

                    column1.addEventListener('scroll', () => syncScroll(column1, column2));
                    column2.addEventListener('scroll', () => syncScroll(column2, column1));

                    const maxLines = Math.max(unit_diff.content1.length, unit_diff.content2.length);

                    // Helper function to render a line with optional inline segments
                    const renderLine = (lineData, column) => {
                        const lineDiv = document.createElement('div');
                        lineDiv.classList.add('diff-line', lineData.status);
                        
                        // Check if this line has inline segments for word-level diff
                        if (lineData.segments && lineData.segments.length > 0) {
                            // Render with inline segments
                            lineData.segments.forEach(segment => {
                                const span = document.createElement('span');
                                span.classList.add('diff-segment', segment.status);
                                span.textContent = segment.text;
                                lineDiv.appendChild(span);
                            });
                        } else {
                            // Render as plain text
                            lineDiv.textContent = lineData.text;
                        }
                        
                        column.appendChild(lineDiv);
                    };

                    for (let i = 0; i < maxLines; i++) {
                        const line1 = unit_diff.content1[i] || { status: 'empty', text: '' };
                        const line2 = unit_diff.content2[i] || { status: 'empty', text: '' };

                        renderLine(line1, column1);
                        renderLine(line2, column2);
                    }

                    contentWrapper.appendChild(column1);
                    contentWrapper.appendChild(column2);
                    pageContainer.appendChild(contentWrapper);
                    diffResultsDiv.appendChild(pageContainer);
                    pageContainers.push(pageContainer); // Store for navigation

                    // Create navigation button
                    const navButton = document.createElement('button');
                    navButton.textContent = unit_index + 1;
                    navButton.addEventListener('click', () => {
                        pageContainer.scrollIntoView({ behavior: 'smooth' });
                        // Highlight active button (optional)
                        Array.from(diffNavigationDiv.children).forEach(btn => btn.classList.remove('active'));
                        navButton.classList.add('active');
                    });
                    diffNavigationDiv.appendChild(navButton);
                });

                // Set first button as active by default
                if (diffNavigationDiv.children.length > 0) {
                    diffNavigationDiv.children[0].classList.add('active');
                }

            } else {
                diffResultsDiv.innerHTML += '<p>没有发现文件差异。</p>';
            }

        } catch (error) {
            console.error('Error:', error);
            errorDiv.textContent = `错误: ${error.message}`;
            errorDiv.style.display = 'block';
        } finally {
            loadingDiv.style.display = 'none'; // Hide loading message
        }
    });
});